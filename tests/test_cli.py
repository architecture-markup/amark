import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from amark import (
    _resolves_inside,
    find_attribute_warnings,
    find_dangling_links,
    find_name_warnings,
    iter_links,
    normalize_id,
    parse_source_identity,
    scan_repository,
    validate_artifacts,
)
from amark.cli import (
    artifacts_from_backstage,
    backstage_entities,
    build_archimate,
    build_c4,
    build_graph,
    build_impact,
    build_tech_inventory,
    init_repository,
    main,
    merge_artifacts_by_id,
    merge_indexes,
)


class ArchitectureMarkupTests(unittest.TestCase):
    def test_scan_repository_reads_markdown_front_matter(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "docs" / "service.md"
            doc.parent.mkdir(parents=True, exist_ok=True)
            doc.write_text(
                "---\n"
                "amark-id: CMP-AUTH\n"
                "amark-kind: component\n"
                "amark-links:\n"
                "  - depends_on:DB-USERS\n"
                "---\n\n"
                "# Authentication Service\n",
                encoding="utf-8",
            )

            artifacts = scan_repository(root)

            self.assertEqual(len(artifacts), 1)
            self.assertEqual(artifacts[0]["id"], "CMP-AUTH")
            self.assertEqual(artifacts[0]["kind"], "component")

    def test_scan_repository_reads_yaml_identity(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            config = root / "pipeline.yml"
            config.write_text(
                "amark-id: PIPELINE-CI\namark-kind: pipeline\nname: Build\n",
                encoding="utf-8",
            )

            artifacts = scan_repository(root)

            self.assertEqual(len(artifacts), 1)
            self.assertEqual(artifacts[0]["id"], "PIPELINE-CI")
            self.assertEqual(artifacts[0]["kind"], "pipeline")

    def test_scan_repository_reads_source_id_marker(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            source = root / "src" / "main.py"
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text(
                "# amark:id=CMP-AUTH\nprint('hello')\n",
                encoding="utf-8",
            )

            artifacts = scan_repository(root)

            self.assertEqual(len(artifacts), 1)
            self.assertEqual(artifacts[0]["id"], "CMP-AUTH")
            self.assertEqual(artifacts[0]["kind"], "")

    def test_validate_artifacts_rejects_missing_id_or_kind(self) -> None:
        artifacts = [
            {"id": "CMP-AUTH", "kind": "", "source": "a.md"},
            {"id": "", "kind": "component", "source": "b.md"},
        ]

        errors = validate_artifacts(artifacts)

        self.assertEqual(len(errors), 2)
        self.assertTrue(any("missing id" in e for e in errors))
        self.assertTrue(any("missing kind" in e for e in errors))

    def test_validate_rejects_invalid_id_grammar(self) -> None:
        errors = validate_artifacts([{"id": "BAD ID", "kind": "system", "source": "x.md"}])
        self.assertTrue(any("invalid id" in e for e in errors))

    def test_validate_detects_intra_repo_id_collision(self) -> None:
        artifacts = [
            {"id": "BE-ORDERS", "kind": "backend", "source": "a.md"},
            {"id": "BE-ORDERS", "kind": "backend", "source": "b.md"},
        ]
        errors = validate_artifacts(artifacts)
        self.assertTrue(any("collision" in e for e in errors))

    def test_validate_allows_identity_declaration_with_definition(self) -> None:
        # source marker (no kind) + definition (kind) for one id -> not an error.
        artifacts = [
            {"id": "BE-ORDERS", "kind": "", "source": "main.py"},
            {"id": "BE-ORDERS", "kind": "backend", "source": "be.md"},
        ]
        self.assertEqual(validate_artifacts(artifacts), [])

    def test_find_name_warnings_flags_unregistered_unnamespaced(self) -> None:
        artifacts = [
            {"id": "A", "kind": "widget", "links": ["frobs:B"], "source": "a.md"},
            {"id": "B", "kind": "backend", "links": ["x-queues:A", "com.acme.saga:A"], "source": "b.md"},
        ]
        warnings = find_name_warnings(artifacts)
        self.assertTrue(any("widget" in w for w in warnings))
        self.assertTrue(any("frobs" in w for w in warnings))
        # namespaced names (x-, reverse-DNS) and registered kinds do not warn.
        self.assertFalse(any("x-queues" in w for w in warnings))
        self.assertFalse(any("com.acme.saga" in w for w in warnings))
        self.assertFalse(any("backend" in w for w in warnings))

    def test_scan_reads_crlf_and_eof_terminated_front_matter(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "crlf.md").write_bytes(
                b"---\r\namark-id: BE-CRLF\r\namark-kind: backend\r\n---\r\n\r\n# X\r\n"
            )
            (root / "noeol.md").write_bytes(
                b"---\namark-id: BE-NOEOL\namark-kind: backend\n---"
            )
            ids = {a["id"] for a in scan_repository(root)}
            self.assertIn("BE-CRLF", ids)
            self.assertIn("BE-NOEOL", ids)

    def test_scan_rejects_yaml_aliases(self) -> None:
        # anchor + alias in front matter is rejected (billion-laughs DoS guard),
        # without crashing the scan; normal files are still processed.
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "bomb.md").write_text(
                "---\namark-id: &a BE-X\namark-kind: *a\n---\n", encoding="utf-8"
            )
            (root / "ok.md").write_text(
                "---\namark-id: BE-OK\namark-kind: backend\n---\n", encoding="utf-8"
            )
            ids = {a["id"] for a in scan_repository(root)}
            self.assertNotIn("BE-X", ids)
            self.assertIn("BE-OK", ids)

    def test_scan_skips_non_utf8_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "image.bin").write_bytes(b"\xff\xfe\x00\x01amark:id=BE-X\x80\x81")
            self.assertEqual(scan_repository(root), [])

    def test_validate_rejects_non_list_links(self) -> None:
        errors = validate_artifacts(
            [{"id": "BE-X", "kind": "backend", "links": "depends_on:Y", "source": "x.md"}]
        )
        self.assertTrue(any("must be a list" in e for e in errors))

    def test_merge_dedups_links_canonically(self) -> None:
        merged = merge_artifacts_by_id(
            [
                {"id": "BE-X", "kind": "backend", "links": ["depends_on:DB-Y"], "source": "a.md"},
                {"id": "BE-X", "kind": "", "links": [{"depends_on": "db-y"}], "source": "b.py"},
            ]
        )
        # string form + mapping form + different case -> one canonical link.
        self.assertEqual(len(merged["BE-X"]["links"]), 1)

    def test_scan_preserves_custom_attributes(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "svc.md").write_text(
                "---\n"
                "amark-id: BE-ORDERS\n"
                "amark-kind: backend\n"
                "amark-text: Handles the order lifecycle\n"
                "amark-team: commerce\n"
                "amark-cost-center: CC-42\n"
                "---\n",
                encoding="utf-8",
            )
            artifacts = scan_repository(root)
            attrs = artifacts[0]["attributes"]
            self.assertEqual(attrs["text"], "Handles the order lifecycle")
            self.assertEqual(attrs["team"], "commerce")
            self.assertEqual(attrs["cost-center"], "CC-42")

    def test_build_c4_uses_amark_text_as_description(self) -> None:
        artifacts = [
            {
                "id": "BE-ORDERS",
                "kind": "backend",
                "links": [],
                "source": "be.md",
                "attributes": {"text": "Handles orders"},
            }
        ]
        document = build_c4(artifacts)
        self.assertIn('"BE-ORDERS", "backend", "Handles orders"', document)

    def test_links_tolerate_whitespace(self) -> None:
        from amark import iter_links
        # string form, YAML-mapping form, and quoted-string-with-space all agree.
        self.assertEqual(list(iter_links(["contains:BE-X"])), [("contains", "BE-X")])
        self.assertEqual(list(iter_links([{"contains": "BE-X"}])), [("contains", "BE-X")])
        self.assertEqual(list(iter_links(["consumes: API-X"])), [("consumes", "API-X")])

    def test_build_c4_renders_storage_as_container_db(self) -> None:
        artifacts = [
            {"id": "STG-BLOBS", "kind": "storage", "links": [], "source": "s.md"},
        ]
        document = build_c4(artifacts)
        self.assertIn('ContainerDb(STG_BLOBS, "STG-BLOBS", "storage")', document)

    def test_build_c4_renders_queue_and_person(self) -> None:
        artifacts = [
            {"id": "SYS-X", "kind": "system", "links": ["contains:QUE-EVENTS"], "source": "sys.md"},
            {"id": "QUE-EVENTS", "kind": "queue", "links": [], "source": "q.md"},
            {"id": "PER-USER", "kind": "person", "links": [], "source": "p.md"},
        ]
        document = build_c4(artifacts)
        self.assertIn('ContainerQueue(QUE_EVENTS, "QUE-EVENTS", "queue")', document)
        self.assertIn('Person(PER_USER, "PER-USER")', document)

    def test_build_c4_renders_unknown_kind_as_generic_container(self) -> None:
        # a namespaced/future kind the spec doesn't define still renders.
        artifacts = [
            {"id": "SYS-X", "kind": "system", "links": ["contains:X-THING"], "source": "sys.md"},
            {"id": "X-THING", "kind": "x-widget", "links": [], "source": "t.md"},
        ]
        document = build_c4(artifacts)
        self.assertIn('Container(X_THING, "X-THING", "x-widget")', document)

    def test_export_archimate_is_wellformed_and_typed(self) -> None:
        import xml.etree.ElementTree as ET

        artifacts = [
            {"id": "SYS-X", "kind": "system", "links": ["contains:BE-X"], "source": "s.md", "attributes": {}},
            {"id": "BE-X", "kind": "backend", "links": ["persists_to:DB-X", "implements:BS-X", "consumes:API-Y"], "source": "be.md", "attributes": {"text": "Orders"}},
            {"id": "DB-X", "kind": "database", "links": [], "source": "db.md", "attributes": {}},
            {"id": "BS-X", "kind": "togaf.business-service", "links": [], "source": "bs.md", "attributes": {}},
            {"id": "API-Y", "kind": "api", "links": [], "source": "api.md", "attributes": {}},
        ]
        document = build_archimate(artifacts)
        root = ET.fromstring(document)  # must be well-formed XML

        am = "{http://www.opengroup.org/xsd/archimate/3.0/}"
        xsi = "{http://www.w3.org/2001/XMLSchema-instance}type"
        types = {
            e.get("identifier"): e.get(xsi) for e in root.iter(f"{am}element")
        }
        self.assertEqual(types["id-BE-X"], "ApplicationComponent")
        self.assertEqual(types["id-DB-X"], "SystemSoftware")
        self.assertEqual(types["id-BS-X"], "BusinessService")
        self.assertEqual(types["id-API-Y"], "ApplicationService")

        rels = [
            (r.get("source"), r.get("target"), r.get(xsi))
            for r in root.iter(f"{am}relationship")
        ]
        self.assertIn(("id-SYS-X", "id-BE-X", "Composition"), rels)  # contains
        self.assertIn(("id-BE-X", "id-BS-X", "Realization"), rels)   # implements
        # persists_to a database: the database serves the backend, because
        # ArchiMate Access may only target a passive element.
        self.assertIn(("id-DB-X", "id-BE-X", "Serving"), rels)
        # consumes swaps endpoints (provider serves consumer)
        self.assertIn(("id-API-Y", "id-BE-X", "Serving"), rels)

    def test_export_maps_cloud_profile_kinds(self) -> None:
        import xml.etree.ElementTree as ET

        artifacts = [
            {"id": "FN-A", "kind": "aws.lambda", "links": [], "source": "a.md", "attributes": {}},
            {"id": "K8S-A", "kind": "aws.eks", "links": [], "source": "b.md", "attributes": {}},
            {"id": "FN-G", "kind": "gcp.cloud-function", "links": [], "source": "c.md", "attributes": {}},
            {"id": "BQ-G", "kind": "gcp.bigquery", "links": [], "source": "d.md", "attributes": {}},
        ]
        root = ET.fromstring(build_archimate(artifacts))
        am = "{http://www.opengroup.org/xsd/archimate/3.0/}"
        xsi = "{http://www.w3.org/2001/XMLSchema-instance}type"
        types = {e.get("identifier"): e.get(xsi) for e in root.iter(f"{am}element")}
        self.assertEqual(types["id-FN-A"], "ApplicationComponent")
        self.assertEqual(types["id-K8S-A"], "Node")
        self.assertEqual(types["id-FN-G"], "ApplicationComponent")
        self.assertEqual(types["id-BQ-G"], "SystemSoftware")

    def test_export_access_type_for_read_write(self) -> None:
        import xml.etree.ElementTree as ET

        artifacts = [
            {"id": "BE-X", "kind": "backend",
             "links": ["reads_from:DB-A", "writes_to:DB-B", "persists_to:DB-C"],
             "source": "be.md", "attributes": {}},
            {"id": "DB-A", "kind": "archimate.data-object", "links": [], "source": "a.md", "attributes": {}},
            {"id": "DB-B", "kind": "archimate.data-object", "links": [], "source": "b.md", "attributes": {}},
            {"id": "DB-C", "kind": "archimate.artifact", "links": [], "source": "c.md", "attributes": {}},
        ]
        root = ET.fromstring(build_archimate(artifacts))
        am = "{http://www.opengroup.org/xsd/archimate/3.0/}"
        xsi = "{http://www.w3.org/2001/XMLSchema-instance}type"
        rels = {
            (r.get("source"), r.get("target")): (r.get(xsi), r.get("accessType"))
            for r in root.iter(f"{am}relationship")
        }
        self.assertEqual(rels[("id-BE-X", "id-DB-A")], ("Access", "Read"))
        self.assertEqual(rels[("id-BE-X", "id-DB-B")], ("Access", "Write"))
        self.assertEqual(rels[("id-BE-X", "id-DB-C")], ("Access", "ReadWrite"))

    def test_export_messaging_and_call_relationships(self) -> None:
        import xml.etree.ElementTree as ET

        artifacts = [
            {"id": "BE-A", "kind": "backend",
             "links": ["publishes_to:QUE-X", "calls:API-B"],
             "source": "a.md", "attributes": {}},
            {"id": "BE-C", "kind": "backend", "links": ["subscribes_to:QUE-X"], "source": "c.md", "attributes": {}},
            {"id": "QUE-X", "kind": "queue", "links": [], "source": "q.md", "attributes": {}},
            {"id": "API-B", "kind": "api", "links": [], "source": "b.md", "attributes": {}},
        ]
        root = ET.fromstring(build_archimate(artifacts))
        am = "{http://www.opengroup.org/xsd/archimate/3.0/}"
        xsi = "{http://www.w3.org/2001/XMLSchema-instance}type"
        rels = {(r.get("source"), r.get("target")): r.get(xsi) for r in root.iter(f"{am}relationship")}
        self.assertEqual(rels[("id-BE-A", "id-QUE-X")], "Flow")     # publishes_to
        self.assertEqual(rels[("id-QUE-X", "id-BE-C")], "Flow")     # subscribes_to (swapped)
        self.assertEqual(rels[("id-API-B", "id-BE-A")], "Serving")  # calls (swapped)

    def test_main_export_writes_output_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "svc.md").write_text(
                "---\namark-id: BE-X\namark-kind: backend\n---\n", encoding="utf-8"
            )
            out = root / "model.xml"
            exit_code = main(["export", str(root), "-o", str(out)])
            self.assertEqual(exit_code, 0)
            self.assertIn("archimate", out.read_text(encoding="utf-8"))

    def test_scan_recognizes_markdown_extension(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "doc.markdown").write_text(
                "---\namark-id: DOC-X\namark-kind: document\n---\n\n# X\n", encoding="utf-8"
            )
            artifacts = scan_repository(root)
            self.assertEqual([a["id"] for a in artifacts], ["DOC-X"])

    def test_init_repository_creates_sample_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            init_repository(root)

            self.assertTrue((root / "docs").exists())
            self.assertTrue((root / "docs" / "overview.md").exists())
            self.assertTrue((root / "README.md").exists())

    def test_main_validate_returns_nonzero_on_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "docs" / "service.md"
            doc.parent.mkdir(parents=True, exist_ok=True)
            doc.write_text(
                "---\namark-id: BAD--ID\namark-kind: component\n---\n\n# Service\n",
                encoding="utf-8",
            )

            exit_code = main(["validate", str(root)])

            self.assertEqual(exit_code, 1)

    def test_build_graph_quotes_tokens_that_could_forge_edges(self) -> None:
        # KRAV: architecture-markup-spec/10
        artifacts = [{
            "id": "BE-A", "kind": "backend", "source": "a.md",
            "links": [{"calls": "X\nBE-EVIL --calls--> DB-SECRET"}],
        }]
        edges = build_graph(artifacts)
        self.assertEqual(len(edges), 1)
        self.assertNotIn("\n", edges[0])
        self.assertIn('"X\\nBE-EVIL --CALLS--> DB-SECRET"', edges[0])
        # Ordinary tokens print unquoted.
        plain = [{"id": "BE-A", "kind": "backend", "source": "a.md", "links": ["calls:BE-B"]}]
        self.assertEqual(build_graph(plain), ["BE-A --calls--> BE-B"])

    def test_main_graph_outputs_relationships(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "docs" / "service.md"
            doc.parent.mkdir(parents=True, exist_ok=True)
            doc.write_text(
                "---\n"
                "amark-id: CMP-AUTH\n"
                "amark-kind: component\n"
                "amark-links:\n"
                "  - depends_on:DB-USERS\n"
                "---\n\n"
                "# Authentication Service\n",
                encoding="utf-8",
            )
            output = []

            class CapturePrints:
                def write(self, text):
                    output.append(text)
                def flush(self):
                    pass

            original_stdout = sys.stdout
            sys.stdout = CapturePrints()
            try:
                exit_code = main(["graph", str(root)])
            finally:
                sys.stdout = original_stdout

            self.assertEqual(exit_code, 0)
            self.assertTrue(any("CMP-AUTH" in line for line in output))

    def test_main_scan_json_emits_valid_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "docs" / "service.md"
            doc.parent.mkdir(parents=True, exist_ok=True)
            doc.write_text(
                "---\namark-id: CMP-AUTH\namark-kind: component\n---\n\n# Service\n",
                encoding="utf-8",
            )

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = main(["scan", str(root), "--format", "json"])

            self.assertEqual(exit_code, 0)
            payload = json.loads(buffer.getvalue())
            self.assertEqual(len(payload), 1)
            self.assertEqual(payload[0]["id"], "CMP-AUTH")
            self.assertEqual(payload[0]["kind"], "component")

    def test_merge_artifacts_collapses_source_marker_and_markdown(self) -> None:
        artifacts = [
            {"id": "BE-ORDERS", "kind": "", "links": [], "source": "src/main.py"},
            {
                "id": "BE-ORDERS",
                "kind": "component",
                "links": ["persists_to:DB-ORDERS"],
                "source": "architecture/orders.md",
            },
        ]

        merged = merge_artifacts_by_id(artifacts)

        self.assertEqual(len(merged), 1)
        self.assertEqual(merged["BE-ORDERS"]["kind"], "component")
        self.assertEqual(merged["BE-ORDERS"]["links"], ["persists_to:DB-ORDERS"])

    def test_build_c4_renders_nodes_edges_and_placeholder(self) -> None:
        artifacts = [
            {"id": "SYS-COMMERCE", "kind": "system", "links": [], "source": "system.md"},
            {
                "id": "BE-ORDERS",
                "kind": "component",
                "links": ["persists_to:DB-ORDERS", "integrates_with:EXT-SERVICENOW"],
                "source": "orders.md",
            },
            {"id": "DB-ORDERS", "kind": "database", "links": [], "source": "db.md"},
        ]

        document = build_c4(artifacts)

        # C4 diagrams are present.
        self.assertIn("C4Context", document)
        self.assertIn("C4Container", document)
        # Element types map from kind.
        self.assertIn('Container(BE_ORDERS, "BE-ORDERS", "component")', document)
        self.assertIn('ContainerDb(DB_ORDERS, "DB-ORDERS", "database")', document)
        # Undefined link target becomes an external placeholder node.
        self.assertIn('System_Ext(EXT_SERVICENOW, "EXT-SERVICENOW")', document)
        # Relationships are rendered with humanized labels.
        self.assertIn('Rel(BE_ORDERS, DB_ORDERS, "persists to")', document)
        # Generated document is itself an AMARK artifact.
        self.assertIn("amark-id: DOC-ARCH-C4", document)

    def test_main_c4_writes_to_output_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "docs" / "service.md"
            doc.parent.mkdir(parents=True, exist_ok=True)
            doc.write_text(
                "---\namark-id: SYS-PLATFORM\namark-kind: system\n---\n\n# Platform\n",
                encoding="utf-8",
            )
            output = root / "docs" / "architecture-c4.md"

            exit_code = main(["c4", str(root), "--output", str(output)])

            self.assertEqual(exit_code, 0)
            self.assertTrue(output.exists())
            self.assertIn("C4Context", output.read_text(encoding="utf-8"))

    def test_merge_indexes_unions_cross_repo_marker_and_definition(self) -> None:
        merged, collisions = merge_indexes(
            [
                (
                    "repo-a",
                    [
                        {
                            "id": "BE-ORDERS",
                            "kind": "component",
                            "links": ["consumes:API-CUSTOMERS"],
                            "source": "a/orders.md",
                        }
                    ],
                ),
                (
                    "repo-b",
                    [
                        {"id": "BE-ORDERS", "kind": "", "links": ["persists_to:DB-ORDERS"], "source": "b/marker.py"},
                        {"id": "FE-PORTAL", "kind": "component", "links": [], "source": "b/portal.md"},
                    ],
                ),
            ]
        )

        ids = {artifact["id"] for artifact in merged}
        self.assertEqual(ids, {"BE-ORDERS", "FE-PORTAL"})
        orders = next(a for a in merged if a["id"] == "BE-ORDERS")
        self.assertEqual(orders["kind"], "component")
        self.assertIn("consumes:API-CUSTOMERS", orders["links"])
        self.assertIn("persists_to:DB-ORDERS", orders["links"])
        self.assertEqual(collisions, [])

    def test_merge_indexes_no_false_collision_within_single_repo(self) -> None:
        # Source marker + Markdown for the same id, both in one repo's index.
        _, collisions = merge_indexes(
            [
                (
                    "repo-a",
                    [
                        {"id": "BE-ORDERS", "kind": "", "links": [], "source": "src/main.py"},
                        {"id": "BE-ORDERS", "kind": "component", "links": [], "source": "arch/orders.md"},
                    ],
                )
            ]
        )

        self.assertEqual(collisions, [])

    def test_main_merge_reports_collision_without_writing_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            index_a = root / "a.json"
            index_b = root / "b.json"
            out = root / "global.json"
            index_a.write_text(
                json.dumps([{"id": "SYS-A", "kind": "system", "links": [], "source": "a.md"}]),
                encoding="utf-8",
            )
            index_b.write_text(
                json.dumps([{"id": "SYS-A", "kind": "system", "links": [], "source": "b.md"}]),
                encoding="utf-8",
            )

            buffer, errors = io.StringIO(), io.StringIO()
            with redirect_stdout(buffer), redirect_stderr(errors):
                exit_code = main(["merge", str(index_a), str(index_b), "-o", str(out)])

            self.assertEqual(exit_code, 1)  # collision -> non-zero
            self.assertIn("COLLISION", errors.getvalue())
            self.assertFalse(out.exists())

    def test_main_merge_c4_format(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            index_a = root / "a.json"
            index_a.write_text(
                json.dumps(
                    [
                        {"id": "SYS-A", "kind": "system", "links": [], "source": "a.md"},
                        {"id": "BE-A", "kind": "component", "links": ["persists_to:DB-A"], "source": "be.md"},
                    ]
                ),
                encoding="utf-8",
            )

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = main(["merge", str(index_a), "--format", "c4", "-o", "-"])

            self.assertEqual(exit_code, 0)
            self.assertIn("C4Container", buffer.getvalue())

    def test_find_dangling_links_flags_only_undefined_targets(self) -> None:
        artifacts = [
            {"id": "BE-ORDERS", "kind": "component", "links": ["persists_to:DB-ORDERS", "consumes:API-GHOST"], "source": "orders.md"},
            {"id": "DB-ORDERS", "kind": "database", "links": [], "source": "db.md"},
        ]

        warnings = find_dangling_links(artifacts)

        self.assertEqual(len(warnings), 1)
        self.assertIn("API-GHOST", warnings[0])
        self.assertNotIn("DB-ORDERS", warnings[0])

    def test_main_validate_warns_but_passes_on_dangling(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "svc.md"
            doc.write_text(
                "---\namark-id: BE-ORDERS\namark-kind: component\namark-links:\n  - integrates_with:EXT-SERVICENOW\n---\n",
                encoding="utf-8",
            )

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = main(["validate", str(root)])

            out = buffer.getvalue()
            self.assertEqual(exit_code, 0)  # dangling is a warning by default
            self.assertIn("WARNING", out)
            self.assertIn("EXT-SERVICENOW", out)
            self.assertIn("Validation passed (with warnings)", out)

    def test_validate_warns_on_marker_defined_in_another_repository(self) -> None:
        # KRAV: architecture-markup-spec/8.4
        # One repository is not a complete corpus: the marker's definition may live
        # in another repository, so validate warns and passes; --strict fails.
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "orders.py").write_text("# amark:id=BE-ORDERS\n", encoding="utf-8")

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = main(["validate", str(root)])
            out = buffer.getvalue()
            self.assertEqual(exit_code, 0)
            self.assertIn("WARNING: missing kind for BE-ORDERS", out)

            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["validate", str(root), "--strict"]), 1)

        # The merged corpus is complete, so there it stays an error.
        self.assertTrue(any(
            "missing kind" in e
            for e in validate_artifacts([{"id": "BE-ORDERS", "kind": "", "source": "a.py"}])
        ))

    def test_c4_and_export_warn_on_an_id_with_no_kind_and_still_write(self) -> None:
        # KRAV: architecture-markup-spec/8.4
        # One repository is not a complete corpus, so a marker whose definition is
        # elsewhere warns, as in validate, instead of blocking the document.
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "orders.py").write_text("# amark:id=BE-ORDERS\n", encoding="utf-8")
            (root / "sys.md").write_text(
                "---\namark-id: SYS-SHOP\namark-kind: system\n"
                "amark-links:\n  - contains:BE-ORDERS\n---\n", encoding="utf-8")
            for argv in (["c4"], ["export"], ["export", "--format", "backstage"]):
                out = io.StringIO()
                err = io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    exit_code = main(argv + [str(root), "-o", "-"])
                self.assertEqual(exit_code, 0, argv)
                self.assertIn("WARNING: missing kind for BE-ORDERS", err.getvalue())
                self.assertIn("SYS", out.getvalue().upper())

    def test_non_ascii_ids_are_not_case_folded_and_fail_validation(self) -> None:
        # KRAV: architecture-markup-spec/7
        # Unicode case mapping would turn `ı` into `I` and `ß` into `SS`, making two
        # different ids equal. Only ASCII letters change case.
        self.assertEqual(normalize_id("be-ı"), "BE-ı")
        self.assertEqual(normalize_id("straße"), "STRAßE")
        self.assertNotEqual(normalize_id("be-ı"), normalize_id("be-i"))
        errors = validate_artifacts([{"id": "be-ı", "kind": "backend", "source": "x.md"}])
        self.assertTrue(any("invalid id" in e for e in errors))

    def test_scan_normalizes_id_case_to_upper(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "svc.md"
            doc.write_text(
                "---\namark-id: be-orders\namark-kind: backend\namark-links:\n  - persists_to:db-orders\n---\n",
                encoding="utf-8",
            )
            marker = root / "main.py"
            marker.write_text("# amark:id=be-orders\n", encoding="utf-8")

            artifacts = scan_repository(root)

            self.assertTrue(all(a["id"] == "BE-ORDERS" for a in artifacts))

    def test_find_dangling_links_is_case_insensitive(self) -> None:
        # link target differs in case from the defined id -> not dangling.
        artifacts = [
            {"id": "BE-ORDERS", "kind": "backend", "links": ["consumes:api-orders"], "source": "be.md"},
            {"id": "API-ORDERS", "kind": "api", "links": [], "source": "api.md"},
        ]

        self.assertEqual(find_dangling_links(artifacts), [])

    def test_merge_indexes_treats_id_case_insensitively(self) -> None:
        merged, collisions = merge_indexes(
            [
                ("repo-a", [{"id": "sys-a", "kind": "system", "links": [], "source": "a.md"}]),
                ("repo-b", [{"id": "SYS-A", "kind": "system", "links": [], "source": "b.md"}]),
            ]
        )

        self.assertEqual([a["id"] for a in merged], ["SYS-A"])
        self.assertEqual([cid for cid, _ in collisions], ["SYS-A"])  # same id, different case

    def test_normalize_id_helper(self) -> None:
        self.assertEqual(normalize_id("  be-orders "), "BE-ORDERS")
        self.assertEqual(normalize_id(""), "")

    def test_main_validate_strict_fails_on_dangling(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "svc.md"
            doc.write_text(
                "---\namark-id: BE-ORDERS\namark-kind: component\namark-links:\n  - integrates_with:EXT-SERVICENOW\n---\n",
                encoding="utf-8",
            )

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = main(["validate", str(root), "--strict"])

            out = buffer.getvalue()
            self.assertEqual(exit_code, 1)  # promoted to error
            self.assertIn("ERROR", out)
            self.assertIn("EXT-SERVICENOW", out)

    def test_iter_links_does_not_invent_edges_from_invalid_mapping(self) -> None:
        # Spec 5.4 requires a string target. Validation reports this malformed
        # mapping; renderers must not invent a different graph from it.
        pairs = list(iter_links([{"depends_on": ["DB-A", "DB-B"]}]))
        self.assertEqual(pairs, [])

    def test_iter_links_string_forms_and_edge_cases(self) -> None:
        self.assertEqual(list(iter_links(["depends_on:DB-USERS"])), [("depends_on", "DB-USERS")])
        # Whitespace is trimmed; mapping and string forms are equivalent.
        self.assertEqual(list(iter_links([{"depends_on": " DB-USERS "}])), [("depends_on", "DB-USERS")])
        # Only the first colon splits; an extra colon stays in the (invalid) target.
        self.assertEqual(list(iter_links(["depends_on:HOST:8080"])), [("depends_on", "HOST:8080")])
        # A string with no colon and a non-list input yield nothing.
        self.assertEqual(list(iter_links(["justtext"])), [])
        self.assertEqual(list(iter_links("depends_on:DB-USERS")), [])

    def test_scan_reads_bom_prefixed_markdown_front_matter(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            doc = root / "svc.md"
            doc.write_bytes(b"\xef\xbb\xbf---\namark-id: BE-X\namark-kind: backend\n---\n\n# X\n")
            artifacts = scan_repository(root)
            self.assertEqual([a["id"] for a in artifacts], ["BE-X"])

    def test_indented_front_matter_delimiter_is_not_metadata(self) -> None:
        # The delimiter must be exactly `---` (spec Section 6.2); an indented one is not.
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "svc.md").write_text(
                "  ---\namark-id: BE-X\namark-kind: backend\n  ---\n", encoding="utf-8"
            )
            self.assertEqual(scan_repository(root), [])

    def test_merge_prefers_non_empty_custom_attribute(self) -> None:
        # A real value from the Markdown definition wins over an empty placeholder
        # that an identity marker carries for the same key.
        artifacts = [
            {"id": "BE-X", "kind": "", "links": [], "source": "main.py",
             "attributes": {"text": ""}},
            {"id": "BE-X", "kind": "backend", "links": [], "source": "x.md",
             "attributes": {"text": "Real description"}},
        ]
        merged = merge_artifacts_by_id(artifacts)
        self.assertEqual(merged["BE-X"]["attributes"]["text"], "Real description")

    def test_main_merge_archimate_format(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            index = root / "repo.json"
            index.write_text(
                json.dumps([
                    {"id": "BE-X", "kind": "backend", "links": ["depends_on:DB-Y"], "source": "x.md"},
                    {"id": "DB-Y", "kind": "database", "links": [], "source": "y.md"},
                ]),
                encoding="utf-8",
            )
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = main(["merge", str(index), "--format", "archimate", "-o", "-"])
            out = buffer.getvalue()
            self.assertEqual(exit_code, 0)
            self.assertIn("<model", out)
            self.assertIn("archimate", out)

    def test_find_name_warnings_enforces_name_grammar(self) -> None:
        # A dot alone does not count as namespaced: a malformed name warns...
        self.assertTrue(
            find_name_warnings([{"id": "BE-X", "kind": "bad.", "links": [], "source": "x.md"}])
        )
        # ...while a well-formed reverse-DNS kind and `x-` relationship are silent.
        ok = [{
            "id": "BE-Y", "kind": "acme.custom-kind",
            "links": ["x-owns:BE-Y"], "source": "y.md",
        }]
        self.assertEqual(find_name_warnings(ok), [])

    def test_scan_repository_reads_json_document(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "template.json").write_text(
                json.dumps({
                    "AWSTemplateFormatVersion": "2010-09-09",
                    "amark-id": "STACK-ORDERS",
                    "amark-kind": "pipeline",
                    "amark-owner": "team-a",
                    "amark-links": ["contains:DB-ORDERS", {"depends_on": "KV-X"}],
                    "Resources": {},
                }),
                encoding="utf-8",
            )
            # JSON without amark keys (a package manifest) carries no metadata...
            (root / "package.json").write_text(
                json.dumps({"name": "orders", "version": "1.0.0"}), encoding="utf-8"
            )
            # ...as do non-object and malformed JSON files.
            (root / "index.json").write_text("[1, 2]", encoding="utf-8")
            (root / "broken.json").write_text("{not json", encoding="utf-8")

            artifacts = scan_repository(root)

            self.assertEqual(len(artifacts), 1)
            self.assertEqual(artifacts[0]["id"], "STACK-ORDERS")
            self.assertEqual(artifacts[0]["kind"], "pipeline")
            self.assertEqual(artifacts[0]["attributes"]["owner"], "team-a")
            self.assertEqual(
                sorted(iter_links(artifacts[0]["links"])),
                [("contains", "DB-ORDERS"), ("depends_on", "KV-X")],
            )

    def test_generate_sbom_emits_valid_cyclonedx(self) -> None:
        script = Path(__file__).resolve().parent.parent / "scripts" / "generate_sbom.py"
        with tempfile.TemporaryDirectory() as tmpdir:
            out = Path(tmpdir) / "sbom.cdx.json"
            result = subprocess.run(
                [sys.executable, str(script), "-o", str(out)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            sbom = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(sbom["bomFormat"], "CycloneDX")
            self.assertEqual(sbom["metadata"]["component"]["name"], "amark")
            names = {c["name"] for c in sbom["components"]}
            self.assertIn("PyYAML", names)
            self.assertIn("CPython", names)

    def test_scan_repository_collects_diagnostics(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "binary.md").write_bytes(b"\xff\xfe\x00not utf-8")
            (root / "broken.md").write_text(
                "---\namark-id: BE-X\namark-kind: [unclosed\n",  # unterminated block
                encoding="utf-8",
            )
            (root / "bad.json").write_text('{"amark-id": broken}', encoding="utf-8")
            (root / "ok.md").write_text(
                "---\namark-id: BE-OK\namark-kind: backend\n---\n", encoding="utf-8"
            )

            diagnostics: list = []
            artifacts = scan_repository(root, diagnostics=diagnostics)

            self.assertEqual([a["id"] for a in artifacts], ["BE-OK"])
            joined = "\n".join(diagnostics)
            self.assertIn("not valid UTF-8", joined)
            self.assertIn("broken.md", joined)
            self.assertIn("bad.json", joined)
            # Diagnostics are opt-in: no list, no side effects.
            self.assertEqual(len(scan_repository(root)), 1)

    def test_cli_prints_diagnostics_by_default_and_quiet_suppresses(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "broken.md").write_text(
                "---\namark-id: BE-X\namark-kind: [unclosed\n", encoding="utf-8"
            )

            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                main(["scan", str(root)])
            self.assertIn("NOTE:", err.getvalue())
            self.assertIn("broken.md", err.getvalue())

            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                main(["scan", str(root), "--quiet"])
            self.assertEqual(err.getvalue(), "")

    def test_find_attribute_warnings_lifecycle_values(self) -> None:
        def artifact(attributes: dict) -> dict:
            return {"id": "BE-X", "kind": "backend", "links": [],
                    "source": "x.md", "attributes": attributes}

        # Registered values (including the `production` alias, any case) are silent.
        self.assertEqual(find_attribute_warnings([artifact({"lifecycle": "active"})]), [])
        self.assertEqual(find_attribute_warnings([artifact({"lifecycle": "Production"})]), [])
        # Unregistered value and non-string owner/text warn.
        self.assertTrue(find_attribute_warnings([artifact({"lifecycle": "sunset"})]))
        self.assertTrue(find_attribute_warnings([artifact({"owner": ["team-a"]})]))
        self.assertTrue(find_attribute_warnings([artifact({"text": 7})]))
        self.assertTrue(find_attribute_warnings([artifact({"technology": ["postgres"]})]))
        self.assertEqual(find_attribute_warnings([artifact({"technology": "postgres-16"})]), [])

    def test_build_tech_inventory_aggregates_tokens(self) -> None:
        artifacts = [
            {"id": "DB-A", "kind": "database", "links": [], "source": "a.md",
             "attributes": {"technology": "Postgres-16"}},
            {"id": "DB-B", "kind": "database", "links": [], "source": "b.md",
             "attributes": {"technology": "postgres-16, pgbouncer"}},
            {"id": "BE-C", "kind": "backend", "links": [], "source": "c.md",
             "attributes": {}},
        ]

        inventory = build_tech_inventory(artifacts)

        # Comma-split, trimmed, case-insensitive aggregation; no-tech skipped.
        self.assertEqual(inventory["postgres-16"], ["DB-A", "DB-B"])
        self.assertEqual(inventory["pgbouncer"], ["DB-B"])
        self.assertNotIn("BE-C", str(inventory))

    def test_tech_command_text_and_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "db.md").write_text(
                "---\namark-id: DB-X\namark-kind: database\n"
                "amark-technology: postgres-16\n---\n",
                encoding="utf-8",
            )

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = main(["tech", str(root)])
            self.assertEqual(exit_code, 0)
            self.assertIn("postgres-16  DB-X", buffer.getvalue())

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                main(["tech", str(root), "--format", "json"])
            self.assertEqual(json.loads(buffer.getvalue()), {"postgres-16": ["DB-X"]})

    def test_build_impact_reports_transitive_dependents(self) -> None:
        artifacts = [
            {"id": "FE-X", "kind": "frontend", "links": ["depends_on:BE-X"],
             "source": "fe.md", "attributes": {}},
            {"id": "BE-X", "kind": "backend", "links": ["persists_to:DB-X"],
             "source": "be.md", "attributes": {}},
            {"id": "DB-X", "kind": "database", "links": [],
             "source": "db.md", "attributes": {}},
        ]

        report = build_impact(artifacts, "db-x")

        self.assertTrue(report["defined"])
        self.assertEqual(report["id"], "DB-X")
        self.assertEqual(report["depends_on"], [])
        impacted = {entry["id"]: entry["depth"] for entry in report["impacted"]}
        self.assertEqual(impacted, {"BE-X": 1, "FE-X": 2})

        undefined = build_impact(artifacts, "DB-MISSING")
        self.assertFalse(undefined["defined"])
        self.assertEqual(undefined["impacted"], [])

    def test_impact_command_json_and_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "be.md").write_text(
                "---\namark-id: BE-X\namark-kind: backend\namark-links:\n"
                "  - persists_to:DB-X\n---\n",
                encoding="utf-8",
            )
            (root / "db.md").write_text(
                "---\namark-id: DB-X\namark-kind: database\n---\n",
                encoding="utf-8",
            )

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = main(["impact", "DB-X", str(root), "--format", "json"])
            report = json.loads(buffer.getvalue())
            self.assertEqual(exit_code, 0)
            self.assertEqual(report["impacted"][0]["id"], "BE-X")

            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = main(["impact", "DB-MISSING", str(root)])
            self.assertEqual(exit_code, 1)

    def test_backstage_entities_export_mapping(self) -> None:
        artifacts = [
            {"id": "SYS-SHOP", "kind": "system", "links": ["contains:BE-ORDERS"],
             "source": "sys.md", "attributes": {}},
            {"id": "BE-ORDERS", "kind": "backend",
             "links": ["exposes:API-ORDERS", "persists_to:DB-ORDERS"],
             "source": "be.md",
             "attributes": {"text": "Orders", "owner": "team-a", "lifecycle": "active"}},
            {"id": "API-ORDERS", "kind": "api", "links": [], "source": "api.md",
             "attributes": {}},
            {"id": "DB-ORDERS", "kind": "database", "links": [], "source": "db.md",
             "attributes": {}},
            {"id": "ADR-1", "kind": "decision", "links": [], "source": "adr.md",
             "attributes": {}},
        ]

        entities, skipped = backstage_entities(artifacts)

        self.assertEqual(skipped, ["ADR-1"])  # no Backstage entity for decisions
        by_name = {e["metadata"]["name"]: e for e in entities}
        orders = by_name["be-orders"]
        self.assertEqual(orders["kind"], "Component")
        self.assertEqual(orders["spec"]["type"], "service")
        self.assertEqual(orders["spec"]["owner"], "team-a")
        self.assertEqual(orders["spec"]["lifecycle"], "production")  # active -> production
        self.assertEqual(orders["spec"]["system"], "sys-shop")
        self.assertEqual(orders["spec"]["providesApis"], ["api-orders"])
        self.assertEqual(orders["spec"]["dependsOn"], ["resource:db-orders"])
        self.assertEqual(by_name["sys-shop"]["kind"], "System")

    def test_artifacts_from_backstage_import(self) -> None:
        entity = {
            "apiVersion": "backstage.io/v1alpha1",
            "kind": "Component",
            "metadata": {"name": "orders-service", "description": "Orders"},
            "spec": {
                "type": "service",
                "owner": "group:default/team-a",
                "lifecycle": "production",
                "system": "commerce",
                "dependsOn": ["resource:default/orders-db"],
                "providesApis": ["orders-api"],
            },
        }

        artifacts = artifacts_from_backstage([("catalog-info.yaml", entity)])

        by_id = {a["id"]: a for a in artifacts}
        orders = by_id["ORDERS-SERVICE"]
        self.assertEqual(orders["kind"], "backend")  # spec.type service refines
        self.assertIn("depends_on:ORDERS-DB", orders["links"])
        self.assertIn("exposes:ORDERS-API", orders["links"])
        self.assertEqual(orders["attributes"]["owner"], "team-a")
        self.assertEqual(orders["attributes"]["lifecycle"], "production")
        # The referenced system is materialized with a contains link.
        commerce = by_id["COMMERCE"]
        self.assertEqual(commerce["kind"], "system")
        self.assertIn("contains:ORDERS-SERVICE", commerce["links"])

    def test_export_backstage_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "be.md").write_text(
                "---\namark-id: BE-X\namark-kind: backend\namark-owner: team-a\n---\n",
                encoding="utf-8",
            )
            buffer = io.StringIO()
            with redirect_stdout(buffer), redirect_stderr(io.StringIO()):
                exit_code = main(["export", str(root), "--format", "backstage", "-o", "-"])
            out = buffer.getvalue()
            self.assertEqual(exit_code, 0)
            self.assertIn("backstage.io/v1alpha1", out)
            self.assertIn("name: be-x", out)


    def test_option_may_precede_the_path(self) -> None:
        """`amark validate --strict <path>` is the order people type, and the
        order the docs use. `command` and `paths` are adjacent optional
        positionals, so argparse alone cannot place a path that arrives after a
        flag."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "be.md").write_text(
                "---\namark-id: BE-X\namark-kind: backend\n"
                "amark-links:\n  - depends_on:DB-MISSING\n---\n",
                encoding="utf-8",
            )
            for argv in (
                ["validate", "--strict", str(root)],
                ["validate", str(root), "--strict"],
                ["--strict", "validate", str(root)],
            ):
                with self.subTest(argv=argv):
                    buffer, err = io.StringIO(), io.StringIO()
                    with redirect_stdout(buffer), redirect_stderr(err):
                        exit_code = main(argv)
                    # The dangling link is a warning, promoted to an error by --strict.
                    self.assertEqual(exit_code, 1, buffer.getvalue() + err.getvalue())
                    self.assertIn("DB-MISSING", buffer.getvalue() + err.getvalue())

    def test_unknown_option_is_still_rejected(self) -> None:
        """Accepting stray positionals must not make typo'd flags pass silently."""
        with self.assertRaises(SystemExit) as raised:
            with redirect_stderr(io.StringIO()):
                main(["scan", "--no-such-flag", "."])
        self.assertEqual(raised.exception.code, 2)

    def test_scanning_is_idempotent_across_generating_a_document(self) -> None:
        """Generating a C4 document into a repository must not change what the
        next scan of that repository finds. Without the generated-by exclusion
        the tool reads back its own output and the same command on unchanged
        sources gives two different answers."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "sys.md").write_text(
                "---\namark-id: SYS-X\namark-kind: system\n"
                "amark-links:\n  - contains:BE-Y\n---\n", encoding="utf-8")
            (root / "be.md").write_text(
                "---\namark-id: BE-Y\namark-kind: backend\n---\n", encoding="utf-8")

            before = {a["id"] for a in scan_repository(root)}
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                main(["c4", str(root), "-o", str(root / "arch.md"), "-q"])
            after = {a["id"] for a in scan_repository(root)}
            self.assertEqual(before, after)

            # It is excluded, not invalid: asking for it produces a well-formed
            # artifact that says what it documents.
            included = scan_repository(root, include_generated=True)
            generated = [a for a in included if a["id"] == "DOC-ARCH-C4"]
            self.assertEqual(len(generated), 1)
            self.assertEqual(generated[0]["attributes"]["generated-by"], "amark c4")
            self.assertIn("documents:SYS-X", generated[0]["links"])

    def test_generated_document_declares_what_it_documents(self) -> None:
        document = build_c4([
            {"id": "SYS-A", "kind": "system", "links": [], "source": "a.md"},
            {"id": "SYS-B", "kind": "system", "links": [], "source": "b.md"},
            {"id": "BE-C", "kind": "backend", "links": [], "source": "c.md"},
        ])
        self.assertIn("amark-generated-by: amark c4", document)
        self.assertIn("  - documents:SYS-A", document)
        self.assertIn("  - documents:SYS-B", document)
        # Only systems: a link to every artifact would be noise, not information.
        self.assertNotIn("documents:BE-C", document)

    def test_missing_path_is_an_error_not_an_empty_pass(self) -> None:
        """`validate` on a mistyped path fails instead of printing "Validation
        passed" and exiting 0."""
        missing = str(Path(tempfile.gettempdir()) / "amark-no-such-dir-42")
        for argv in (["validate", missing], ["scan", missing], ["c4", missing, "-o", "-"]):
            with self.subTest(argv=argv):
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    exit_code = main(argv)
                self.assertEqual(exit_code, 2, out.getvalue())
                self.assertIn("no such file or directory", err.getvalue())
                self.assertNotIn("Validation passed", out.getvalue())

    def test_unknown_command_suggests_the_right_one(self) -> None:
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            exit_code = main(["scna", "."])
        self.assertEqual(exit_code, 2)
        self.assertIn("Did you mean 'scan'?", err.getvalue())
        self.assertIn("validate", err.getvalue())  # lists what does exist

    def test_undefined_id_points_at_the_merged_index(self) -> None:
        """The commonest cause of "not defined" is that the id lives in another
        repository, so the message says how to ask the estate instead."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "be.md").write_text(
                "---\namark-id: BE-ORDERS\namark-kind: backend\n---\n", encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                exit_code = main(["impact", "BE-ORDER", str(root), "-q"])
            self.assertEqual(exit_code, 1)
            self.assertIn("Did you mean: BE-ORDERS?", err.getvalue())
            self.assertIn("merged index", err.getvalue())

    def test_impact_reads_index_files_for_the_cross_repo_answer(self) -> None:
        """A dependent is usually in a repository the target has never heard of.
        Scanning one repo gives a confident-looking answer that is simply short:
        the estate's truth is in the merged index, so impact has to read it."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            orders = root / "order-management"
            orders.mkdir()
            (orders / "api.md").write_text(
                "---\namark-id: API-ORDERS\namark-kind: api\n---\n", encoding="utf-8")
            (orders / "be.md").write_text(
                "---\namark-id: BE-ORDERS\namark-kind: backend\n"
                "amark-links:\n  - exposes:API-ORDERS\n---\n", encoding="utf-8")
            # The dependant lives in another repository entirely.
            field = root / "field-service"
            field.mkdir()
            (field / "be.md").write_text(
                "---\namark-id: BE-FIELD\namark-kind: backend\n"
                "amark-links:\n  - calls:API-ORDERS\n---\n", encoding="utf-8")

            index_dir = root / "idx"
            index_dir.mkdir()
            for repo in (orders, field):
                buffer = io.StringIO()
                with redirect_stdout(buffer), redirect_stderr(io.StringIO()):
                    main(["scan", str(repo), "--format", "json", "-q"])
                (index_dir / f"{repo.name}.json").write_text(buffer.getvalue(),
                                                             encoding="utf-8")

            def impacted(argv):
                buffer = io.StringIO()
                with redirect_stdout(buffer), redirect_stderr(io.StringIO()):
                    main(argv)
                return {e["id"] for e in json.loads(buffer.getvalue())["impacted"]}

            # One repository alone cannot see the cross-repo dependant.
            self.assertEqual(
                impacted(["impact", "API-ORDERS", str(orders), "--format", "json", "-q"]),
                {"BE-ORDERS"})
            # The indexes together can.
            both = impacted(["impact", "API-ORDERS",
                             str(index_dir / "order-management.json"),
                             str(index_dir / "field-service.json"), "--format", "json", "-q"])
            self.assertEqual(both, {"BE-ORDERS", "BE-FIELD"})
            # Directories and indexes may be mixed.
            self.assertEqual(
                impacted(["impact", "API-ORDERS", str(orders),
                          str(index_dir / "field-service.json"), "--format", "json", "-q"]),
                {"BE-ORDERS", "BE-FIELD"})

    def test_tech_reads_index_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            index = root / "index.json"
            index.write_text(json.dumps([
                {"id": "DB-A", "kind": "database", "links": [], "source": "a.md",
                 "attributes": {"technology": "postgres-16"}},
            ]), encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer), redirect_stderr(io.StringIO()):
                main(["tech", str(index), "--format", "json", "-q"])
            self.assertEqual(json.loads(buffer.getvalue()), {"postgres-16": ["DB-A"]})

    def test_unreadable_index_is_an_error_not_an_empty_answer(self) -> None:
        """Silently returning "nothing is impacted" for a broken index would be
        the worst possible failure for this command."""
        with tempfile.TemporaryDirectory() as tmpdir:
            broken = Path(tmpdir) / "broken.json"
            broken.write_text("not json at all", encoding="utf-8")
            err = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                exit_code = main(["impact", "BE-X", str(broken), "-q"])
            self.assertEqual(exit_code, 2)
            self.assertIn("cannot read index", err.getvalue())

            wrong_shape = Path(tmpdir) / "object.json"
            wrong_shape.write_text('{"artifacts": []}', encoding="utf-8")
            err = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                exit_code = main(["tech", str(wrong_shape), "-q"])
            self.assertEqual(exit_code, 2)
            self.assertIn("not a JSON list", err.getvalue())

    def test_documents_default_to_the_output_directory(self) -> None:
        """Commands that produce a committable artifact write to
        docs/architecture-markup/ relative to the working directory, so a repo
        gets its generated architecture in one predictable place."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "svc.md").write_text(
                "---\namark-id: SYS-X\namark-kind: system\n"
                "amark-links:\n  - contains:BE-Y\n---\n", encoding="utf-8")
            (root / "be.md").write_text(
                "---\namark-id: BE-Y\namark-kind: backend\n---\n", encoding="utf-8")

            cwd = Path.cwd()
            work = root / "workdir"
            work.mkdir()
            try:
                os.chdir(work)
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(main(["c4", str(root), "-q"]), 0)
                written = work / "docs" / "architecture-markup" / "architecture-c4.md"
                self.assertTrue(written.exists(), "c4 did not use the default directory")
                self.assertIn("C4Context", written.read_text(encoding="utf-8"))

                # Each format gets its own name, so one does not clobber another.
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    main(["export", str(root), "-q"])
                self.assertTrue(
                    (work / "docs" / "architecture-markup" / "model.archimate").exists())

                # --out-dir moves the whole directory.
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    main(["c4", str(root), "--out-dir", "build", "-q"])
                self.assertTrue((work / "build" / "architecture-c4.md").exists())
            finally:
                os.chdir(cwd)

    def test_dash_output_keeps_stdout_available(self) -> None:
        """`-o -` is the escape hatch: documents must stay pipeable."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "be.md").write_text(
                "---\namark-id: BE-Y\namark-kind: backend\n---\n", encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer), redirect_stderr(io.StringIO()):
                self.assertEqual(main(["c4", str(root), "-o", "-", "-q"]), 0)
            self.assertIn("C4Context", buffer.getvalue())
            self.assertFalse((Path(tmpdir) / "docs").exists())

    def test_amarkignore_excludes_paths_from_discovery(self) -> None:
        """Spec 8.1.1: a repository may hold marked-up files that are not part of
        its own architecture - generated example repos, fixtures, vendored code."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "real.md").write_text(
                "---\namark-id: BE-REAL\namark-kind: backend\n---\n", encoding="utf-8")
            (root / "samples").mkdir()
            (root / "samples" / "demo.md").write_text(
                "---\namark-id: SYS-DEMO\namark-kind: system\n---\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "example.md").write_text(
                "---\namark-id: DOC-EXAMPLE\namark-kind: document\n---\n", encoding="utf-8")
            (root / "docs" / "keep.md").write_text(
                "---\namark-id: DOC-KEEP\namark-kind: document\n---\n", encoding="utf-8")

            self.assertEqual(
                {a["id"] for a in scan_repository(root)},
                {"BE-REAL", "SYS-DEMO", "DOC-EXAMPLE", "DOC-KEEP"},
            )

            (root / ".amarkignore").write_text(
                "# generated example repository\nsamples/\ndocs/example.md\n",
                encoding="utf-8",
            )
            diagnostics: list = []
            ids = {a["id"] for a in scan_repository(root, diagnostics=diagnostics)}
            self.assertEqual(ids, {"BE-REAL", "DOC-KEEP"})
            # Exclusions are reported, so a silently missing artifact is traceable.
            self.assertTrue(any("samples/" in d for d in diagnostics), diagnostics)

    def test_amarkignore_is_relative_to_the_scan_root(self) -> None:
        """Exclusion is a property of the scan (spec 8.1.1): scanning inside an
        excluded directory still finds its artifacts."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / ".amarkignore").write_text("samples/\n", encoding="utf-8")
            (root / "samples").mkdir()
            (root / "samples" / "demo.md").write_text(
                "---\namark-id: SYS-DEMO\namark-kind: system\n---\n", encoding="utf-8")

            self.assertEqual(scan_repository(root), [])
            self.assertEqual(
                {a["id"] for a in scan_repository(root / "samples")}, {"SYS-DEMO"})

    def test_amarkignore_supports_globs_and_comments(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / ".amarkignore").write_text(
                "\n# blank lines and comments are ignored\n*.fixture.md\nvendor/*/gen\n",
                encoding="utf-8",
            )
            (root / "a.fixture.md").write_text(
                "---\namark-id: BE-FIXTURE\namark-kind: backend\n---\n", encoding="utf-8")
            generated = root / "vendor" / "lib" / "gen"
            generated.mkdir(parents=True)
            (generated / "x.md").write_text(
                "---\namark-id: BE-GEN\namark-kind: backend\n---\n", encoding="utf-8")
            (root / "b.md").write_text(
                "---\namark-id: BE-KEEP\namark-kind: backend\n---\n", encoding="utf-8")

            self.assertEqual({a["id"] for a in scan_repository(root)}, {"BE-KEEP"})

    def test_marker_is_only_a_declaration_inside_a_comment(self) -> None:
        """Spec 6.4: the identity marker declares an id only when it sits inside a
        comment in the host language. Matching the bare pattern anywhere made any
        text that merely mentions the syntax - documentation, a test fixture, an
        error message - look like a declaration."""
        accepted = [
            ("# amark:id=CMP-AUTH", ".py"),
            ("// amark:id=CMP-AUTH", ".go"),
            ("    // amark:id=CMP-AUTH", ".cs"),
            ("func main() { // amark:id=CMP-AUTH", ".go"),      # trailing comment
            ("/* amark:id=CMP-AUTH */", ".c"),
            ("<!-- amark:id=CMP-AUTH -->", ".html"),
            ("-- amark:id=CMP-AUTH", ".sql"),
            ("; amark:id=CMP-AUTH", ".clj"),
            ("x = 1\n# amark:id=CMP-AUTH\ny = 2", ".py"),
            ("# amark:id CMP-AUTH", ".py"),                     # whitespace form
            ("# amark:id=CMP-AUTH", ".unheard-of"),             # unknown extension
            ("@* amark:id=CMP-AUTH *@", ".razor"),
            ("@* amark:id=CMP-AUTH *@", ".cshtml"),
            ("(* amark:id=CMP-AUTH *)", ".ml"),
            ("(* amark:id=CMP-AUTH *)", ".fs"),
            ("{ amark:id=CMP-AUTH }", ".pas"),
            ("{- amark:id=CMP-AUTH -}", ".hs"),
            ("! amark:id=CMP-AUTH", ".f90"),
            ("% amark:id=CMP-AUTH", ".m"),
            ("      *> amark:id=CMP-AUTH", ".cbl"),
            ("REM amark:id=CMP-AUTH", ".bat"),
            (":: amark:id=CMP-AUTH", ".cmd"),
        ]
        for text, suffix in accepted:
            with self.subTest(accepted=text, suffix=suffix):
                artifact = parse_source_identity(text, suffix)
                self.assertIsNotNone(artifact, text)
                self.assertEqual(artifact["id"], "CMP-AUTH")

        rejected = [
            ('msg = "# amark:id=CMP-AUTH"', ".py"),             # string literal
            ('"amark:id marker present but unparsable "', ".py"),
            ('<span class="c"># amark:id=CMP-AUTH</span>', ".html"),  # markup text
            ("print('amark:id=CMP-AUTH')", ".py"),
            ("amark:id=CMP-AUTH", ".py"),                       # no comment at all
            ('echo "REM amark:id=CMP-AUTH"', ".bat"),
            ('<p title="@* amark:id=CMP-AUTH *@"></p>', ".razor"),
            ('msg = "! amark:id=CMP-AUTH"', ".f90"),
        ]
        for text, suffix in rejected:
            with self.subTest(rejected=text, suffix=suffix):
                self.assertIsNone(parse_source_identity(text, suffix), text)

    def test_yaml_file_holds_one_artifact_per_document(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "architecture.yaml").write_text(
                "amark-id: BE-SHOP-ORDERS\namark-kind: backend\n"
                "amark-links:\n  - exposes:API-SHOP-ORDERS\n"
                "---\n"
                "apiVersion: v1\nkind: ConfigMap\n"
                "---\n"
                "amark-id: API-SHOP-ORDERS\namark-kind: api\n",
                encoding="utf-8",
            )
            artifacts = scan_repository(root)
            self.assertEqual([(a["id"], a["source"]) for a in artifacts],
                             [("BE-SHOP-ORDERS", "architecture.yaml#1"),
                              ("API-SHOP-ORDERS", "architecture.yaml#3")])
            self.assertEqual(validate_artifacts(artifacts), [])

    def test_two_definitions_in_one_yaml_file_collide(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "architecture.yaml").write_text(
                "amark-id: DB-X\namark-kind: database\n---\n"
                "amark-id: db-x\namark-kind: database\n",
                encoding="utf-8",
            )
            errors = validate_artifacts(scan_repository(root))
            self.assertEqual(errors, ["id collision: DB-X defined in "
                                      "architecture.yaml#1, architecture.yaml#2"])

    def test_a_second_markdown_front_matter_block_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "all.md").write_text(
                "---\namark-id: BE-X\namark-kind: backend\n---\n\n"
                "---\namark-id: DB-X\namark-kind: database\n---\n",
                encoding="utf-8",
            )
            (root / "rule.md").write_text(
                "---\namark-id: BE-Y\namark-kind: backend\n---\n\nText\n\n---\n\nMore\n",
                encoding="utf-8",
            )
            notes: list = []
            artifacts = scan_repository(root, diagnostics=notes)
            self.assertEqual([a["id"] for a in artifacts], ["BE-X", "BE-Y"])
            self.assertEqual(notes, ["only the first front matter block is read; list several "
                                     "artifacts under amark-artifacts instead: all.md"])

    def test_markdown_lists_several_artifacts_under_amark_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "architecture.md").write_text(
                "---\n"
                "amark-artifacts:\n"
                "  - amark-id: BE-SHOP-API\n"
                "    amark-kind: backend\n"
                "    amark-owner: team-shop\n"
                "    amark-links:\n"
                "      - persists_to:db-shop-orders\n"
                "\n"
                "  - amark-id: DB-SHOP-ORDERS\n"
                "    amark-kind: database\n"
                "---\n\n# Shop\n",
                encoding="utf-8",
            )
            artifacts = scan_repository(root)
            self.assertEqual(
                [(a["id"], a["source"], a["links"], a["attributes"]) for a in artifacts],
                [("BE-SHOP-API", "architecture.md#1", ["persists_to:DB-SHOP-ORDERS"],
                  {"owner": "team-shop"}),
                 ("DB-SHOP-ORDERS", "architecture.md#2", [], {})])
            self.assertEqual(validate_artifacts(artifacts), [])

    def test_amark_artifacts_entries_are_validated(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "architecture.md").write_text(
                "---\n"
                "amark-artifacts:\n"
                "  - amark-id: DB-X\n    amark-kind: database\n"
                "  - amark-text: no id here\n"
                "  - amark-id: db-x\n    amark-kind: database\n"
                "---\n",
                encoding="utf-8",
            )
            (root / "both.md").write_text(
                "---\namark-id: SYS-Y\namark-kind: system\n"
                "amark-artifacts:\n  - amark-id: BE-Y\n    amark-kind: backend\n---\n",
                encoding="utf-8",
            )
            errors = validate_artifacts(scan_repository(root))
            self.assertEqual(errors, [
                "missing id in architecture.md#2",
                "both amark-id and amark-artifacts at the top of both.md",
                "id collision: DB-X defined in architecture.md#1, architecture.md#3",
            ])

    def test_yaml_with_one_amark_document_keeps_the_plain_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "deploy.yaml").write_text(
                "apiVersion: v1\nkind: Service\n---\n"
                "apiVersion: apps/v1\nkind: Deployment\namark-id: BE-ORDERS\n",
                encoding="utf-8",
            )
            artifacts = scan_repository(root)
            self.assertEqual([(a["id"], a["source"]) for a in artifacts],
                             [("BE-ORDERS", "deploy.yaml")])

    def test_multi_document_yaml_without_amark_keys_falls_back_to_a_marker(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "deploy.yaml").write_text(
                "# amark:id=BE-ORDERS\napiVersion: v1\nkind: Service\n---\n"
                "apiVersion: apps/v1\nkind: Deployment\n",
                encoding="utf-8",
            )
            artifacts = scan_repository(root)
            self.assertEqual([(a["id"], a["kind"], a["source"]) for a in artifacts],
                             [("BE-ORDERS", "", "deploy.yaml")])

    def test_amark_artifacts_that_is_not_a_list_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "architecture-markup.md").write_text(
                "---\namark-artifacts:\n  amark-id: BE-X\n  amark-kind: backend\n---\n",
                encoding="utf-8",
            )
            notes: list = []
            self.assertEqual(scan_repository(root, diagnostics=notes), [])
            self.assertEqual(notes, ["amark-artifacts is not a list, no artifact extracted: "
                                     "architecture-markup.md"])

    def test_amark_artifacts_with_crlf_line_endings(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "architecture-markup.md").write_bytes(
                b"---\r\namark-artifacts:\r\n  - amark-id: BE-X\r\n    amark-kind: backend\r\n"
                b"\r\n  - amark-id: DB-X\r\n    amark-kind: database\r\n---\r\n\r\n# X\r\n"
            )
            self.assertEqual([a["id"] for a in scan_repository(root)], ["BE-X", "DB-X"])

    def test_amark_artifacts_entries_follow_the_single_artifact_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "architecture-markup.md").write_text(
                "---\n"
                "amark-artifacts:\n"
                "  - amark-id: BE-X\n"
                "  - amark-id: DOC-X\n    amark-kind: document\n    amark-generated-by: tool\n"
                "---\n",
                encoding="utf-8",
            )
            artifacts = scan_repository(root)
            self.assertEqual([(a["id"], a["kind"]) for a in artifacts], [("BE-X", "")])
            self.assertEqual(validate_artifacts(artifacts, require_definitions=False), [])

    def test_front_matter_example_further_down_is_not_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "guide.md").write_text(
                "---\namark-id: BE-X\namark-kind: backend\n---\n\n# Guide\n\n"
                "```markdown\n---\namark-id: BE-Y\namark-kind: backend\n---\n```\n",
                encoding="utf-8",
            )
            notes: list = []
            artifacts = scan_repository(root, diagnostics=notes)
            self.assertEqual([a["id"] for a in artifacts], ["BE-X"])
            self.assertEqual(notes, [])

    def test_c4_next_to_architecture_markup_does_not_change_the_scan(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            folder = root / "docs" / "architecture"
            folder.mkdir(parents=True)
            (folder / "architecture-markup.md").write_text(
                "---\namark-artifacts:\n"
                "  - amark-id: SYS-X\n    amark-kind: system\n    amark-links:\n"
                "      - contains:BE-X\n"
                "  - amark-id: BE-X\n    amark-kind: backend\n"
                "---\n",
                encoding="utf-8",
            )
            before = scan_repository(root)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                exit_code = main(["c4", str(root), "-o",
                                  str(folder / "architecture-markup-c4.md"), "-q"])
            self.assertEqual(exit_code, 0)
            self.assertTrue((folder / "architecture-markup-c4.md").is_file())
            self.assertEqual(scan_repository(root), before)

    def test_skill_example_is_valid_markup(self) -> None:
        skill = (Path(__file__).resolve().parents[1] / "skills" / "introduce-amark"
                 / "SKILL.md").read_text(encoding="utf-8")
        start = skill.index("```markdown\n", skill.index("## Phase 2")) + len("```markdown\n")
        example = "\n".join(line[3:] for line in skill[start:skill.index("```", start)].splitlines())
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "architecture-markup.md").write_text(example, encoding="utf-8")
            artifacts = scan_repository(root)
            self.assertGreater(len(artifacts), 1)
            self.assertEqual(validate_artifacts(artifacts), [])
            self.assertEqual(find_name_warnings(artifacts), [])
            self.assertEqual(find_attribute_warnings(artifacts), [])

    def test_yaml_without_amark_keys_falls_back_to_a_comment_marker(self) -> None:
        """Spec 6.3: an infrastructure file whose own schema rejects extra
        top-level keys - a GitHub Actions workflow, a Kubernetes manifest -
        declares identity with the comment marker instead."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "publish.yml").write_text(
                "name: publish\n\n# amark:id=DEP-WEB\n\non:\n  push:\n    branches: [main]\n",
                encoding="utf-8",
            )
            # A workflow that only mentions the syntax in a string must not count.
            (root / "other.yml").write_text(
                'name: other\njobs:\n  x:\n    steps:\n      - run: echo "amark:id=NOT-THIS"\n',
                encoding="utf-8",
            )
            artifacts = scan_repository(root)
            self.assertEqual([a["id"] for a in artifacts], ["DEP-WEB"])
            self.assertEqual(artifacts[0]["kind"], "")  # identity only

    def test_first_marker_in_a_comment_wins(self) -> None:
        """Spec 6.4: the first marker in document order is authoritative - but a
        mention that is not in a comment must not count as the first one."""
        text = 'note = "amark:id=NOT-THIS"\n# amark:id=BUT-THIS\n'
        artifact = parse_source_identity(text, ".py")
        self.assertIsNotNone(artifact)
        self.assertEqual(artifact["id"], "BUT-THIS")

    def _write_indexes(self, root: Path) -> list:
        """Two per-repo indexes where one links to an id no repository defines."""
        (root / "a.json").write_text(json.dumps([{
            "id": "SYS-A", "kind": "system",
            "links": ["integrates_with:EXT-NOWHERE", "contains:SYS-B"],
            "source": "a/README.md", "attributes": {},
        }]), encoding="utf-8")
        (root / "b.json").write_text(json.dumps([{
            "id": "SYS-B", "kind": "system", "links": [],
            "source": "b/README.md", "attributes": {},
        }]), encoding="utf-8")
        return [str(root / "a.json"), str(root / "b.json")]

    def test_merge_reports_dangling_links_across_the_corpus(self) -> None:
        """The merged index is a complete corpus (spec 8.4), so it is the only
        place a cross-repo dangling reference can be detected. Without this,
        a link to an id defined in no repository passed with exit 0."""
        with tempfile.TemporaryDirectory() as tmpdir:
            paths = self._write_indexes(Path(tmpdir))
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                exit_code = main(["merge", "-o", "-"] + paths)
            # Expected within one repo, so a warning by default (spec 8.5).
            self.assertEqual(exit_code, 0)
            self.assertIn("EXT-NOWHERE", err.getvalue())
            self.assertIn("WARNING", err.getvalue())
            # A link that resolves in another index must not be reported.
            self.assertNotIn("SYS-B links", err.getvalue())

    def test_merge_strict_promotes_dangling_to_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            paths = self._write_indexes(Path(tmpdir))
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                exit_code = main(["merge", "--strict", "-o", "-"] + paths)
            self.assertEqual(exit_code, 1)
            self.assertIn("ERROR", err.getvalue())
            self.assertIn("EXT-NOWHERE", err.getvalue())

    def test_merge_diagnostics_do_not_pollute_stdout(self) -> None:
        """merge writes the merged document to stdout, so a caller piping it
        into jq must not receive diagnostics in the same stream."""
        with tempfile.TemporaryDirectory() as tmpdir:
            paths = self._write_indexes(Path(tmpdir))
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                main(["merge", "-o", "-"] + paths)
            parsed = json.loads(out.getvalue())
            self.assertEqual({a["id"] for a in parsed}, {"SYS-A", "SYS-B"})

    def test_scan_does_not_descend_into_vcs_directories(self) -> None:
        """A .git store holds history, not the repository's files (spec 8.1).
        Metadata found there would describe a past state of the repo."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "be.md").write_text(
                "---\namark-id: BE-REAL\namark-kind: backend\n---\n", encoding="utf-8"
            )
            git_dir = root / ".git"
            git_dir.mkdir()
            (git_dir / "stale.md").write_text(
                "---\namark-id: BE-DELETED\namark-kind: backend\n---\n", encoding="utf-8"
            )
            ids = {artifact["id"] for artifact in scan_repository(root)}
            self.assertIn("BE-REAL", ids)
            self.assertNotIn("BE-DELETED", ids)

    def _run(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_init_does_not_overwrite_existing_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "README.md").write_text("# Mine\n", encoding="utf-8")
            init_repository(root)
            self.assertEqual((root / "README.md").read_text(encoding="utf-8"), "# Mine\n")
            self.assertTrue((root / "docs" / "overview.md").exists())

    def test_validate_rejects_extra_paths_and_non_directories(self) -> None:
        """Using only the first path, or walking a file as an empty directory,
        would print "Validation passed" about something never checked."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            good, bad = root / "good", root / "bad"
            good.mkdir()
            bad.mkdir()
            (good / "a.md").write_text("---\namark-id: BE-A\namark-kind: backend\n---\n", encoding="utf-8")
            (bad / "b.md").write_text("---\namark-id: BE B\namark-kind: backend\n---\n", encoding="utf-8")
            self.assertEqual(self._run(["validate", str(good), str(bad)])[0], 2)
            self.assertEqual(self._run(["validate", str(good / "a.md")])[0], 2)
            self.assertEqual(self._run(["validate", str(good)])[0], 0)

    def test_scan_json_serialises_yaml_dates(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            (Path(tmpdir) / "a.md").write_text(
                "---\namark-id: BE-A\namark-kind: backend\namark-reviewed: 2026-01-05\n---\n",
                encoding="utf-8")
            code, out, _ = self._run(["scan", tmpdir, "--format", "json"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)[0]["attributes"]["reviewed"], "2026-01-05")

    def test_c4_has_no_relation_to_an_undrawn_kind_or_empty_target(self) -> None:
        document = build_c4([
            {"id": "SYS-A", "kind": "system", "links": ["contains:BE-A"], "source": "s.md"},
            {"id": "BE-A", "kind": "backend", "links": ["implements:REQ-1", "depends_on:"], "source": "b.md"},
            {"id": "REQ-1", "kind": "requirement", "links": [], "source": "r.md"},
        ])
        self.assertNotIn("REQ_1", document)
        self.assertNotIn("Rel(BE_A, ,", document)
        self.assertNotIn('System_Ext(, "")', document)

    def test_c4_does_not_render_ids_that_break_the_grammar(self) -> None:
        document = build_c4([
            {"id": "SYS-A\n```\n<img src=x>", "kind": "system", "links": [], "source": "s.md"},
            {"id": "BE-A", "kind": "backend", "links": [], "source": "b.md",
             "attributes": {"owner": "a|b<script>"}},
        ])
        self.assertNotIn("<img", document)
        self.assertNotIn("<script>", document)
        self.assertIn("a\\|b&lt;script&gt;", document)

    def test_c4_survives_a_non_string_kind(self) -> None:
        self.assertIn("BE-A", build_c4([{"id": "BE-A", "kind": 2024, "links": [], "source": "b.md"}]))

    def test_malformed_index_entries_and_unwritable_output_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            index = root / "i.json"
            index.write_text('[1, "a"]', encoding="utf-8")
            self.assertEqual(self._run(["merge", str(index), "-o", "-"])[0], 2)
            self.assertEqual(self._run(["impact", "BE-A", str(index)])[0], 2)
            (root / "a.md").write_text("---\namark-id: BE-A\namark-kind: backend\n---\n", encoding="utf-8")
            blocker = root / "file"
            blocker.write_text("", encoding="utf-8")
            self.assertEqual(self._run(["c4", str(root), "-o", str(blocker / "x.md")])[0], 2)

    def test_deeply_nested_json_does_not_abort_the_scan(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "deep.json").write_text("[" * 200000, encoding="utf-8")
            (root / "a.md").write_text("---\namark-id: BE-A\namark-kind: backend\n---\n", encoding="utf-8")
            self.assertEqual([a["id"] for a in scan_repository(root)], ["BE-A"])

    def test_vb_comment_marker_is_recognised(self) -> None:
        self.assertEqual(parse_source_identity("' amark:id=CMP-VB\n", ".vb")["id"], "CMP-VB")
        self.assertIsNone(parse_source_identity('x = "amark:id=CMP-VB"\n', ".vb"))

    def test_marker_id_follows_the_id_grammar_and_stays_on_one_line(self) -> None:
        self.assertEqual(
            parse_source_identity("<!-- amark:id=CMP-AUTH-->\n", ".html")["id"], "CMP-AUTH")
        self.assertIsNone(parse_source_identity("# see amark:id\nimport os\n", ".py"))

    def test_impact_follows_inverse_relationships_backwards(self) -> None:
        artifacts = [
            {"id": "API-A", "kind": "api", "links": ["called_by:FE-A"], "source": "a.md"},
            {"id": "FE-A", "kind": "frontend", "links": [], "source": "f.md"},
        ]
        self.assertEqual([i["id"] for i in build_impact(artifacts, "API-A")["impacted"]], ["FE-A"])
        self.assertEqual(build_impact(artifacts, "FE-A")["impacted"], [])

    def test_archimate_keeps_read_and_write_access_to_one_store(self) -> None:
        document = build_archimate([
            {"id": "BE-A", "kind": "backend", "links": ["reads_from:DB-A", "writes_to:DB-A"], "source": "b.md"},
            {"id": "DB-A", "kind": "archimate.data-object", "links": [], "source": "d.md"},
        ])
        self.assertIn('accessType="Read"', document)
        self.assertIn('accessType="Write"', document)

    def test_format_is_the_only_output_option(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            self.assertEqual(self._run(["scan", tmpdir, "--format", "text"])[0], 0)
            self.assertEqual(self._run(["validate", tmpdir, "--format", "json"])[0], 2)
            self.assertEqual(self._run(["scan", tmpdir, "--format", "c4"])[0], 2)
            with self.assertRaises(SystemExit):
                self._run(["scan", tmpdir, "--json"])

    def test_import_of_a_missing_path_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            code, out, _ = self._run(
                ["import", "--format", "backstage", str(Path(tmpdir) / "nope.yaml"), "-o", "-"])
            self.assertEqual(code, 2)
            self.assertEqual(out, "")

    def test_impact_and_tech_warn_on_a_marker_defined_elsewhere(self) -> None:
        # KRAV: architecture-markup-spec/8.4
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "x.py").write_text("# amark:id=LIB-X\n", encoding="utf-8")
            (root / "b.md").write_text(
                "---\namark-id: BE-B\namark-kind: backend\n"
                "amark-links:\n  - depends_on:LIB-X\n---\n", encoding="utf-8")
            for argv in (["impact", "BE-B", str(root)], ["tech", str(root)]):
                code, _, err = self._run(argv)
                self.assertEqual(code, 0, argv)
                self.assertIn("WARNING: missing kind for LIB-X", err)

    def test_an_apostrophe_does_not_hide_a_later_marker(self) -> None:
        for text, suffix in (
            ("description: it's fine\n# amark:id=SVC-Y\n", ".yaml"),
            ("fn f(x: &'static str) {}\n// amark:id=RS-X\n", ".rs"),
            ("(setq x 'foo)\n; amark:id=EL-X\n", ".el"),
        ):
            with self.subTest(suffix=suffix):
                self.assertIsNotNone(parse_source_identity(text, suffix))

    def test_scan_json_is_valid_for_any_yaml_attribute(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            (Path(tmpdir) / "a.md").write_text(
                "---\namark-id: BE-A\namark-kind: backend\n"
                "amark-reviews:\n  2026-01-05: ok\n  1: one\namark-score: .nan\n---\n",
                encoding="utf-8")
            code, out, _ = self._run(["scan", tmpdir, "--format", "json"])
            self.assertEqual(code, 0)
            # RFC 8259 has no NaN; parse_constant fails on one.
            data = json.loads(out, parse_constant=lambda name: self.fail(name))
            self.assertEqual(data[0]["attributes"]["reviews"], {"2026-01-05": "ok", "1": "one"})
            self.assertEqual(data[0]["attributes"]["score"], "nan")

    @unittest.skipIf(os.name == "nt", "POSIX file modes")
    def test_a_new_document_gets_the_umask_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "a.md").write_text("---\namark-id: BE-A\namark-kind: backend\n---\n",
                                       encoding="utf-8")
            old = os.umask(0o022)
            try:
                self._run(["export", str(root), "-o", str(root / "out.xml")])
            finally:
                os.umask(old)
            self.assertEqual((root / "out.xml").stat().st_mode & 0o777, 0o644)

    def test_amarkignore_with_a_byte_order_mark(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "fixtures").mkdir()
            (root / "fixtures" / "a.md").write_text(
                "---\namark-id: FIX-A\namark-kind: backend\n---\n", encoding="utf-8")
            (root / ".amarkignore").write_bytes(b"\xef\xbb\xbffixtures/\n")
            self.assertEqual(scan_repository(root), [])

    def test_c4_unassigned_boundary_alias_cannot_clash_with_an_id(self) -> None:
        document = build_c4([{"id": "UNASSIGNED", "kind": "backend", "links": [],
                              "source": "a.md", "attributes": {}}])
        self.assertIn('System_Boundary(_UNASSIGNED, "Unassigned")', document)
        self.assertIn("Container(UNASSIGNED,", document)

    def test_c4_context_shows_only_what_links_to_a_system(self) -> None:
        document = build_c4([
            {"id": "SYS-A", "kind": "system", "links": ["integrates_with:EXT-A"],
             "source": "s.md", "attributes": {}},
            {"id": "EXT-A", "kind": "external", "links": [], "source": "e.md", "attributes": {}},
            {"id": "PER-LONE", "kind": "person", "links": [], "source": "p.md", "attributes": {}},
            {"id": "BE-A", "kind": "backend", "links": ["depends_on:DB-X"],
             "source": "b.md", "attributes": {}},
        ])
        context = document.split("## Level 2")[0]
        self.assertIn("System_Ext(EXT_A", context)
        self.assertNotIn("PER_LONE", context)
        self.assertNotIn("DB_X", context)  # undefined target linked from a backend

    def test_c4_context_lifts_member_links_to_their_systems(self) -> None:
        document = build_c4([
            {"id": "SYS-A", "kind": "system", "links": ["contains:BE-A"],
             "source": "a.md", "attributes": {}},
            {"id": "SYS-B", "kind": "system", "links": ["contains:API-B", "contains:BE-B"],
             "source": "b.md", "attributes": {}},
            {"id": "BE-A", "kind": "backend",
             "links": ["consumes:API-B", "depends_on:BE-B", "integrates_with:EXT-PAY"],
             "source": "ba.md", "attributes": {}},
            {"id": "API-B", "kind": "api", "links": [], "source": "ab.md", "attributes": {}},
            {"id": "BE-B", "kind": "backend", "links": ["exposes:API-B"],
             "source": "bb.md", "attributes": {}},
        ])
        context = document.split("## Level 2")[0]
        self.assertIn('Rel(SYS_A, SYS_B, "consumes, depends on")', context)
        self.assertIn('Rel(SYS_A, EXT_PAY, "integrates with")', context)
        self.assertEqual(context.count("Rel("), 2)  # no self-loop for BE-B -> API-B

    def test_backstage_import_sources_are_relative(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            catalog = Path(tmpdir) / "team" / "catalog-info.yaml"
            catalog.parent.mkdir()
            catalog.write_text(
                "apiVersion: backstage.io/v1alpha1\nkind: Component\nmetadata:\n"
                "  name: orders\nspec:\n  type: service\n  owner: team-a\n",
                encoding="utf-8")
            code, out, _ = self._run(["import", "--format", "backstage", tmpdir, "-o", "-"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)[0]["source"], "team/catalog-info.yaml#document-1")

    def test_scan_keeps_one_of_each_duplicate_link(self) -> None:
        # KRAV: architecture-markup-spec/3.4
        with tempfile.TemporaryDirectory() as tmpdir:
            (Path(tmpdir) / "a.md").write_text(
                "---\namark-id: BE-A\namark-kind: backend\namark-links:\n"
                '  - depends_on:DB-X\n  - "depends_on: db-x"\n  - depends_on: DB-X\n---\n',
                encoding="utf-8")
            self.assertEqual(scan_repository(tmpdir)[0]["links"], ["depends_on:DB-X"])

    def test_metadata_is_read_as_yaml_1_2(self) -> None:
        # KRAV: architecture-markup-spec/6.2
        with tempfile.TemporaryDirectory() as tmpdir:
            (Path(tmpdir) / "a.md").write_text(
                "---\namark-id: NO\namark-kind: backend\namark-links:\n  - depends_on: ON\n"
                "amark-flag: yes\namark-count: 017\namark-on: true\n---\n", encoding="utf-8")
            artifact = scan_repository(tmpdir)[0]
            self.assertEqual(artifact["id"], "NO")
            self.assertEqual(artifact["links"], ["depends_on:ON"])
            self.assertEqual(artifact["attributes"],
                             {"flag": "yes", "count": 17, "on": True})

    def test_archimate_access_to_a_database_becomes_serving(self) -> None:
        document = build_archimate([
            {"id": "BE-A", "kind": "backend", "links": ["reads_from:DB-A"], "source": "b.md"},
            {"id": "DB-A", "kind": "database", "links": [], "source": "d.md"},
        ])
        self.assertIn('source="id-DB-A" target="id-BE-A" xsi:type="Serving"', document)
        self.assertNotIn("Access", document)



class SpecMustRuleTests(unittest.TestCase):
    def test_discovery_does_not_follow_a_symlink_outside_the_root(self) -> None:
        # KRAV: architecture-markup-spec/8.1
        # KRAV: architecture-markup-spec/10
        with tempfile.TemporaryDirectory() as tmpdir:
            outside = Path(tmpdir) / "outside"
            outside.mkdir()
            (outside / "secret.md").write_text(
                "---\namark-id: DOC-OUTSIDE\namark-kind: document\n---\n", encoding="utf-8")
            root = Path(tmpdir) / "repo"
            root.mkdir()
            (root / "in.md").write_text(
                "---\namark-id: DOC-IN\namark-kind: document\n---\n", encoding="utf-8")
            try:
                (root / "linked-dir").symlink_to(outside, target_is_directory=True)
                (root / "linked.md").symlink_to(outside / "secret.md")
            except (OSError, NotImplementedError):
                self.skipTest("symbolic links are not available")
            ids = [a["id"] for a in scan_repository(root, diagnostics=[])]
            self.assertEqual(ids, ["DOC-IN"])

    def test_yaml_tags_are_not_executed(self) -> None:
        # KRAV: architecture-markup-spec/10
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            marker = root / "executed"
            payload = (
                f"!!python/object/apply:os.system [\"touch {marker}\"]")
            (root / "svc.yaml").write_text(
                f"amark-id: BE-X\namark-kind: backend\namark-text: {payload}\n",
                encoding="utf-8")
            (root / "doc.md").write_text(
                f"---\namark-id: DOC-X\namark-kind: document\namark-text: {payload}\n---\n",
                encoding="utf-8")
            (root / "obj.yaml").write_text(
                "!!python/object:os.PathLike {}\n", encoding="utf-8")
            artifacts = scan_repository(root, diagnostics=[])
            self.assertFalse(marker.exists())
            self.assertEqual(validate_artifacts(artifacts), [])
            self.assertEqual([a["id"] for a in artifacts], [])

    def test_no_inverse_edge_for_a_relationship_without_a_registered_inverse(self) -> None:
        # KRAV: architecture-markup-spec/B
        artifacts = [
            {"id": "BE-A", "kind": "backend", "links": ["depends_on:DB-B"], "source": "a.md"},
            {"id": "DB-B", "kind": "database", "links": [], "source": "b.md"},
        ]
        report = build_impact(artifacts, "DB-B")
        self.assertEqual(report["depends_on"], [])
        self.assertEqual([i["id"] for i in report["impacted"]], ["BE-A"])
        report = build_impact(artifacts, "BE-A")
        self.assertEqual(report["impacted"], [])
        self.assertEqual(build_graph(artifacts), ["BE-A --depends_on--> DB-B"])

    def test_custom_amark_attribute_is_not_a_validation_error(self) -> None:
        # KRAV: architecture-markup-spec/3.6
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "svc.md").write_text(
                "---\namark-id: BE-X\namark-kind: backend\n"
                "amark-cost-center: \"4711\"\namark-x-tier: [1, 2]\n---\n",
                encoding="utf-8")
            artifacts = scan_repository(root)
            self.assertEqual(artifacts[0]["attributes"]["cost-center"], "4711")
            self.assertEqual(validate_artifacts(artifacts), [])
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["validate", "--strict", str(root)]), 0)

    def test_a_directory_that_resolves_outside_the_root_is_not_inside(self) -> None:
        # KRAV: architecture-markup-spec/8.1
        # Discovery prunes with this check, which also catches Windows junctions.
        with tempfile.TemporaryDirectory() as tmpdir:
            root = (Path(tmpdir) / "repo").resolve()
            (root / "sub").mkdir(parents=True)
            self.assertTrue(_resolves_inside(root / "sub", root))
            self.assertFalse(_resolves_inside(root / "..", root))
            self.assertFalse(_resolves_inside(Path(tmpdir), root))

    def test_scan_json_matches_the_published_schema(self) -> None:
        import re
        repo = Path(__file__).resolve().parents[1]
        schema = json.loads(
            (repo / "docs" / "schema" / "scan-index.schema.json").read_text(encoding="utf-8"))
        item = schema["items"]
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "svc.md").write_text(
                "---\namark-id: be-orders\namark-kind: Backend\namark-reviewed: 2026-01-05\n"
                "amark-links:\n  - depends_on: db-orders\n---\n", encoding="utf-8")
            (root / "db.yaml").write_text(
                "amark-id: DB-ORDERS\namark-kind: database\n", encoding="utf-8")
            (root / "q.json").write_text(
                '{"amark-id": "QUE-ORDERS", "amark-kind": "queue"}', encoding="utf-8")
            (root / "orders.py").write_text("# amark:id=BE-ORDERS\n", encoding="utf-8")
            with redirect_stdout(out):
                self.assertEqual(main(["scan", "--format", "json", "-q", str(root)]), 0)
        index = json.loads(out.getvalue())
        self.assertEqual(len(index), 4)
        self.assertTrue(index)
        for artifact in index:
            self.assertEqual(set(artifact), set(item["required"]))
            self.assertEqual(set(artifact), set(item["properties"]))
            self.assertRegex(artifact["id"], item["properties"]["id"]["pattern"])
            self.assertIsInstance(artifact["kind"], str)
            self.assertIsInstance(artifact["attributes"], dict)
            self.assertIsInstance(artifact["source"], str)
            link_pattern = item["properties"]["links"]["items"]["pattern"]
            for link in artifact["links"]:
                self.assertTrue(re.match(link_pattern, link), link)

    def test_include_generated_validates_and_outputs_generated_artifacts(self) -> None:
        # KRAV: architecture-markup-spec/3.11
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "gen.md").write_text(
                "---\namark-id: DOC-GEN\namark-kind: document\n"
                "amark-generated-by: a tool\namark-links:\n  - documents:bad--id\n---\n",
                encoding="utf-8")
            for argv, expected_code in ((["validate"], 0), (["validate", "--include-generated"], 1)):
                out = io.StringIO()
                with redirect_stdout(out):
                    self.assertEqual(main(argv + [str(root)]), expected_code)
            out = io.StringIO()
            with redirect_stdout(out):
                main(["scan", "--include-generated", str(root)])
            self.assertIn("DOC-GEN", out.getvalue())
            out = io.StringIO()
            with redirect_stdout(out):
                main(["scan", str(root)])
            self.assertNotIn("DOC-GEN", out.getvalue())


if __name__ == "__main__":
    unittest.main()
