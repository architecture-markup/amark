# Homebrew formula (binary variant): installs the standalone `amark` binary from
# the GitHub release - no Python required. See packaging/homebrew/README.md for how
# to host this as a tap. After each release, update `version` and every `sha256`
# from the release's amark-<os>-<arch>.sha256 assets.
#
# There is no macOS x86_64 build: the release matrix uses GitHub's macos-latest,
# which is Apple silicon, and PyInstaller cannot cross-compile. Homebrew refuses
# the formula on Intel Macs (`depends_on arch: :arm64`); they install from PyPI.
class Amark < Formula
  desc "Architecture Markup - make your repository self-describing"
  homepage "https://github.com/architecture-markup/amark"
  version "0.1.0"
  license "MIT"

  on_macos do
    depends_on arch: :arm64
    url "https://github.com/architecture-markup/amark/releases/download/v0.1.0/amark-macos-arm64"
    sha256 "0000000000000000000000000000000000000000000000000000000000000000" # REPLACE: amark-macos-arm64
  end

  on_linux do
    on_arm do
      url "https://github.com/architecture-markup/amark/releases/download/v0.1.0/amark-linux-arm64"
      sha256 "0000000000000000000000000000000000000000000000000000000000000000" # REPLACE: amark-linux-arm64
    end
    on_intel do
      url "https://github.com/architecture-markup/amark/releases/download/v0.1.0/amark-linux-x64"
      sha256 "0000000000000000000000000000000000000000000000000000000000000000" # REPLACE: amark-linux-x64
    end
  end

  def install
    # The downloaded asset keeps its release file name; install it as `amark`.
    bin.install Dir["amark-*"].first => "amark"
  end

  test do
    (testpath/"svc.md").write("---\namark-id: BE-X\namark-kind: backend\n---\n")
    assert_match "BE-X", shell_output("#{bin}/amark scan #{testpath}")
  end
end
