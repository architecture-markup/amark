"""Regression tests for data that must not silently become a clean corpus."""
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from amark import find_attribute_warnings, parse_source_identity, scan_repository, validate_artifacts
from amark.cli import (
    artifacts_from_backstage, backstage_entities, build_archimate, build_c4,
    build_graph, build_impact, collect_backstage_documents, init_repository,
    main, merge_indexes, write_document,
)


def invoke(*args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(args))
    return code, out.getvalue(), err.getvalue()


def artifact(aid="BE-A", kind="backend", **extra):
    return dict(id=aid, kind=kind, source=aid + ".md", links=[], **extra)


class IntegrityTests(unittest.TestCase):
    def test_comment_markers_inside_strings_are_not_declarations(self):
        for source, suffix in (
            ('const s = "/* amark:id=FAKE */";\n// amark:id=REAL', ".js"),
            ('const s = `\n// amark:id=FAKE\n`;\n// amark:id=REAL', ".js"),
            ('s = """\n# amark:id=FAKE\n"""\n# amark:id=REAL', ".py"),
        ):
            with self.subTest(source=source):
                self.assertEqual(parse_source_identity(source, suffix)["id"], "REAL")
        for invalid in ("BE--A", "BE_A", "BE-A-", "BE-A.extra"):
            self.assertIsNone(parse_source_identity("# amark:id=" + invalid, ".py"))
        self.assertEqual(parse_source_identity(
            "<p>Don't guess</p><!-- amark:id=REAL -->", ".html")["id"], "REAL")

    def test_valid_escaped_json_keys_are_still_discovered(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.json"
            path.write_text('{"amark\\u002did": "BE-A", "amark\\u002dkind": "backend"}')
            self.assertEqual(scan_repository(tmp)[0]["id"], "BE-A")

    def test_falsey_non_list_links_remain_validation_errors_after_scanning(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for value in (False, 0, "", {}):
                with self.subTest(value=value):
                    (root / "a.json").write_text(json.dumps({
                        "amark-id": "BE-A", "amark-kind": "backend", "amark-links": value,
                    }))
                    self.assertTrue(validate_artifacts(scan_repository(root)))

    def test_invalid_link_elements_and_scalar_types_are_reported(self):
        for link in (False, 42, "garbage", ":BE-A", "calls:", {},
                     {"calls": "A", "consumes": "B"}, {"calls": ["A", "B"]},
                     {"calls": 42}, "calls:BAD ID", "bad relation:BE-A"):
            with self.subTest(link=link):
                a = artifact()
                a["links"] = [link]
                self.assertTrue(validate_artifacts([a]))
        for field in ("id", "kind"):
            a = artifact()
            a[field] = 42
            self.assertTrue(validate_artifacts([a]))

    def test_merge_validates_candidates_before_collapsing_and_keeps_old_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            index, output = root / "index.json", root / "result.json"
            output.write_text("previous good result\n")
            for candidates in ([artifact(), {**artifact(), "source": "duplicate.md"}],
                               [dict(id="", kind="backend")],
                               [{**artifact(), "links": False}]):
                with self.subTest(candidates=candidates):
                    index.write_text(json.dumps(candidates))
                    code, _, err = invoke("merge", str(index), "-o", str(output))
                    self.assertEqual(code, 1, err)
                    self.assertEqual(output.read_text(), "previous good result\n")

    def test_cross_repo_identity_markers_are_not_duplicate_definitions(self):
        _, collisions = merge_indexes([
            ("repo-a", [artifact()]),
            ("repo-b", [{**artifact(), "kind": "", "source": "src/main.py"}]),
        ])
        self.assertEqual(collisions, [])

    def test_structurally_broken_indexes_are_usage_errors_for_every_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for value in ("bad", 42, ["owner"]):
                path.write_text(json.dumps([artifact(attributes=value)]))
                for command in (("merge",), ("tech",), ("impact", "BE-A")):
                    with self.subTest(value=value, command=command):
                        code, _, err = invoke(*command, str(path), "-o", "-")
                        self.assertEqual(code, 2, err)
                        self.assertIn("attributes", err)

    def test_init_creates_a_corpus_that_passes_strict_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            init_repository(tmp)
            code, out, err = invoke("validate", "--strict", tmp)
            self.assertEqual(code, 0, out + err)

    def test_projections_are_independent_of_artifact_and_link_order(self):
        artifacts = [artifact("SYS-A", "system"), artifact("BE-B"), artifact("DB-C", "database")]
        artifacts[0]["links"] = ["contains:BE-B", "contains:DB-C"]
        artifacts[1]["links"] = ["writes_to:DB-C", "reads_from:DB-C"]
        permuted = [{**a, "links": list(reversed(a["links"]))} for a in reversed(artifacts)]
        for renderer in (build_c4, build_archimate, build_graph):
            with self.subTest(renderer=renderer.__name__):
                self.assertEqual(renderer(artifacts), renderer(permuted))

    def test_inverse_link_to_missing_artifact_does_not_crash_impact(self):
        a = artifact()
        a["links"] = ["called_by:BE-MISSING"]
        report = build_impact([a], "BE-A")
        self.assertEqual(report["impacted"][0]["id"], "BE-MISSING")
        self.assertFalse(report["impacted"][0]["defined"])
        self.assertEqual(report["depends_on"], [])

    def test_inverse_dependencies_are_consistent_in_reports_and_backstage(self):
        api, frontend = artifact("API-A", "api"), artifact("FE-A", "frontend")
        api["links"] = ["called_by:FE-A"]
        report = build_impact([api, frontend], "FE-A")
        self.assertEqual(report["depends_on"][0]["target"], "API-A")
        entities, _ = backstage_entities([api, frontend])
        by_name = {entity["metadata"]["name"]: entity["spec"] for entity in entities}
        self.assertNotIn("dependsOn", by_name["api-a"])
        self.assertEqual(by_name["fe-a"]["dependsOn"], ["api:api-a"])

    def test_null_optional_attributes_and_blank_owner_warn(self):
        warnings = find_attribute_warnings([artifact(attributes={
            "text": None, "owner": "  ", "technology": None, "lifecycle": None,
            "generated-by": None,
        })])
        self.assertEqual(len(warnings), 5)

    def test_failed_atomic_replace_keeps_previous_document_and_cleans_temp_file(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "document.md"
            path.write_text("previous\n")
            with patch.object(Path, "replace", side_effect=OSError("disk error")):
                with self.assertRaises(OSError):
                    write_document(path, "new", "test")
            self.assertEqual(path.read_text(), "previous\n")
            self.assertEqual(list(Path(tmp).iterdir()), [path])

    def test_backstage_import_errors_keep_previous_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            catalog, output = root / "catalog-info.yaml", root / "index.json"
            output.write_text("previous\n")
            for content in ("[broken", "", "apiVersion: backstage.io/v1alpha1\n"
                            "kind: Component\nmetadata: nope\nspec: {}\n",
                            "apiVersion: backstage.io/v1alpha1\nkind: Component\n"
                            "metadata: {name: a}\nspec: {dependsOn: b}\n"):
                with self.subTest(content=content):
                    catalog.write_text(content)
                    code, out, err = invoke("import", "--format", "backstage", str(catalog),
                                            "-o", str(output))
                    self.assertEqual(code, 2, err)
                    self.assertEqual(out, "")
                    self.assertEqual(output.read_text(), "previous\n")

    def test_backstage_namespace_references_and_normalization_collisions(self):
        def entity(name, namespace="default", **spec):
            return {"kind": "Component", "metadata": {"name": name, "namespace": namespace},
                    "spec": spec}
        imported = artifacts_from_backstage([
            ("a", entity("orders", "payments", system="shop", dependsOn=["resource:shared/db"])),
            ("b", entity("orders", "retail")),
        ])
        by_id = {a["id"]: a for a in imported}
        self.assertEqual(set(by_id), {"PAYMENTS-ORDERS", "PAYMENTS-SHOP", "RETAIL-ORDERS"})
        self.assertIn("depends_on:SHARED-DB", by_id["PAYMENTS-ORDERS"]["links"])
        self.assertIn("contains:PAYMENTS-ORDERS", by_id["PAYMENTS-SHOP"]["links"])
        with self.assertRaisesRegex(ValueError, "collision"):
            artifacts_from_backstage([("a", entity("orders.api")), ("b", entity("orders-api"))])

    def test_backstage_discovery_skips_vcs_and_symlinked_catalogs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / ".git" / "catalog-info.yaml").write_text("[broken")
            outside = root / "outside.yaml"
            outside.write_text("[broken")
            (root / "catalog-info.yaml").symlink_to(outside)
            self.assertEqual(collect_backstage_documents([str(root)]), [])

    def test_c4_includes_incoming_actor_edges_and_escapes_relation_labels(self):
        system, backend, person = artifact("SYS-A", "system"), artifact(), artifact("PERSON-A", "person")
        system["links"] = ["contains:BE-A"]
        person["links"] = ["calls:BE-A"]
        backend["links"] = ['x-evil\")\n```<script>:PERSON-A']
        document = build_c4([system, backend, person])
        containers = document.split("C4Container", 1)[1]
        self.assertIn('Person_Ext(PERSON_A, "PERSON-A")', containers)
        self.assertIn('Rel(PERSON_A, BE_A, "calls")', containers)
        self.assertNotIn("<script>", document)
        self.assertNotIn('x-evil\")', document)

    def test_document_commands_do_not_write_invalid_corpora(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bad.md").write_text("---\namark-id: BE-A\namark-kind: backend\n"
                                         "amark-links: false\n---\n")
            for command in ("c4", "export"):
                code, out, err = invoke(command, tmp, "-o", "-")
                self.assertEqual(code, 1, err)
                self.assertEqual(out, "")

    def test_archimate_remains_valid_xml_with_control_characters_in_text(self):
        from xml.etree import ElementTree
        document = build_archimate([artifact(attributes={"text": "text\x00with\x1finvalid chars"})])
        ElementTree.fromstring(document)
        self.assertNotIn("\x00", document)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "requires POSIX special files")
    def test_discovery_skips_special_files_without_opening_them(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            os.mkfifo(str(Path(tmp) / "pipe"))
            original = Path.read_text
            def read(path, *args, **kwargs):
                self.assertNotEqual(path.name, "pipe", "must not open a FIFO")
                return original(path, *args, **kwargs)
            with patch.object(Path, "read_text", read):
                self.assertEqual(scan_repository(tmp), [])
