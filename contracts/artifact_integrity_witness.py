# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

from genlayer import *
import json

MAX_RECORDED_ASSETS = 12


def _safe_segment(value: str) -> bool:
    """Allow one path segment only; hosts are fixed below, preventing URL injection."""
    if not value or len(value) > 100:
        return False
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-+"
    for char in value:
        if char not in allowed:
            return False
    return True


def _is_sha256(value: str) -> bool:
    if not isinstance(value, str) or len(value) != 64:
        return False
    allowed = "0123456789abcdefABCDEF"
    for char in value:
        if char not in allowed:
            return False
    return True


class ArtifactIntegrityWitness(gl.Contract):
    last_status: str
    last_report: str
    last_checker: str
    witness_count: u256
    match_count: u256
    mismatch_count: u256
    no_comparable_count: u256
    unavailable_count: u256
    history: DynArray[str]

    def __init__(self):
        self.last_status = "NOT_CHECKED"
        self.last_report = "{}"
        self.last_checker = ""
        self.witness_count = u256(0)
        self.match_count = u256(0)
        self.mismatch_count = u256(0)
        self.no_comparable_count = u256(0)
        self.unavailable_count = u256(0)

    @gl.public.write
    def witness_release(
        self,
        package_name: str,
        version: str,
        github_owner: str,
        github_repo: str,
        github_tag: str,
    ) -> str:
        # Inputs are identifiers, not arbitrary URLs. This keeps requests on the
        # two public APIs used by this primitive.
        for value in [package_name, version, github_owner, github_repo, github_tag]:
            if not _safe_segment(value):
                raise gl.vm.UserError("Inputs must be non-empty URL-safe path segments (max 100 chars).")

        pypi_url = "https://pypi.org/pypi/" + package_name + "/" + version + "/json"
        github_url = (
            "https://api.github.com/repos/"
            + github_owner
            + "/"
            + github_repo
            + "/releases/tags/"
            + github_tag
        )

        def fetch_normalized_snapshot() -> str:
            try:
                pypi_response = gl.nondet.web.get(pypi_url)
                github_response = gl.nondet.web.get(github_url)

                # Deliberately rely on the response body and expected JSON shape,
                # not an HTTP-status attribute; Studio runtimes have differed here.
                pypi_data = json.loads(pypi_response.body.decode("utf-8"))
                github_data = json.loads(github_response.body.decode("utf-8"))

                if not isinstance(pypi_data, dict) or not isinstance(github_data, dict):
                    return json.dumps({"status": "SOURCE_UNAVAILABLE", "assets": []}, sort_keys=True)

                if "urls" not in pypi_data or "assets" not in github_data:
                    return json.dumps({"status": "SOURCE_UNAVAILABLE", "assets": []}, sort_keys=True)

                pypi_files = pypi_data.get("urls")
                github_assets = github_data.get("assets")
                if not isinstance(pypi_files, list) or not isinstance(github_assets, list):
                    return json.dumps({"status": "SOURCE_UNAVAILABLE", "assets": []}, sort_keys=True)

                pypi_hashes = {}
                for item in pypi_files:
                    if not isinstance(item, dict):
                        continue
                    filename = item.get("filename", "")
                    digests = item.get("digests", {})
                    if not isinstance(filename, str) or not isinstance(digests, dict):
                        continue
                    digest = digests.get("sha256", "")
                    if _is_sha256(digest):
                        pypi_hashes[filename] = digest.lower()

                github_hashes = {}
                for item in github_assets:
                    if not isinstance(item, dict):
                        continue
                    filename = item.get("name", "")
                    digest = item.get("digest", "")
                    if not isinstance(filename, str) or not isinstance(digest, str):
                        continue
                    if digest.startswith("sha256:"):
                        digest = digest[7:]
                    if _is_sha256(digest):
                        github_hashes[filename] = digest.lower()

                common_names = [name for name in sorted(pypi_hashes.keys()) if name in github_hashes]
                if not common_names:
                    return json.dumps({
                        "status": "NO_COMPARABLE_ARTIFACT",
                        "shared_count": 0,
                        "match_count": 0,
                        "mismatch_count": 0,
                        "assets": [],
                    }, sort_keys=True)

                matching = 0
                mismatching = 0
                recorded = []
                for filename in common_names:
                    pypi_sha = pypi_hashes[filename]
                    github_sha = github_hashes[filename]
                    if pypi_sha == github_sha:
                        matching += 1
                    else:
                        mismatching += 1
                    if len(recorded) < MAX_RECORDED_ASSETS:
                        recorded.append({
                            "filename": filename,
                            "pypi_sha256": pypi_sha,
                            "github_sha256": github_sha,
                        })

                status = "MISMATCH" if mismatching > 0 else "MATCH"
                return json.dumps({
                    "status": status,
                    "shared_count": len(common_names),
                    "match_count": matching,
                    "mismatch_count": mismatching,
                    "assets": recorded,
                }, sort_keys=True)

            except Exception:
                # Keep transient HTTP/JSON failures as a stable, compact result.
                return json.dumps({"status": "SOURCE_UNAVAILABLE", "assets": []}, sort_keys=True)

        agreed_snapshot = json.loads(
            gl.eq_principle.strict_eq(fetch_normalized_snapshot)
        )

        report = {
            "package": package_name,
            "version": version,
            "github_repo": github_owner + "/" + github_repo,
            "github_tag": github_tag,
            "status": agreed_snapshot.get("status", "SOURCE_UNAVAILABLE"),
            "shared_count": agreed_snapshot.get("shared_count", 0),
            "match_count": agreed_snapshot.get("match_count", 0),
            "mismatch_count": agreed_snapshot.get("mismatch_count", 0),
            "assets": agreed_snapshot.get("assets", []),
        }
        report_json = json.dumps(report, sort_keys=True)

        self.witness_count = self.witness_count + u256(1)
        self.last_status = report["status"]
        self.last_report = report_json
        self.last_checker = gl.message.sender_address.as_hex.lower()
        self.history.append(report_json)

        if report["status"] == "MATCH":
            self.match_count = self.match_count + u256(1)
        elif report["status"] == "MISMATCH":
            self.mismatch_count = self.mismatch_count + u256(1)
        elif report["status"] == "NO_COMPARABLE_ARTIFACT":
            self.no_comparable_count = self.no_comparable_count + u256(1)
        else:
            self.unavailable_count = self.unavailable_count + u256(1)

        return report_json

    @gl.public.view
    def get_state(self) -> str:
        return json.dumps({
            "last_status": self.last_status,
            "last_checker": self.last_checker,
            "witness_count": str(int(self.witness_count)),
            "match_count": str(int(self.match_count)),
            "mismatch_count": str(int(self.mismatch_count)),
            "no_comparable_count": str(int(self.no_comparable_count)),
            "unavailable_count": str(int(self.unavailable_count)),
            "history_count": str(len(self.history)),
        }, sort_keys=True)

    @gl.public.view
    def get_last_report(self) -> str:
        return self.last_report

    @gl.public.view
    def get_history_entry(self, index: u256) -> str:
        if index >= u256(len(self.history)):
            raise gl.vm.UserError("History index is out of range.")
        return self.history[index]
