"""Manual API integration check for a running Writ backend.

This script is intentionally not a pytest module. It calls a live backend and
creates temporary test records, then deletes them. By default it avoids real LLM
endpoints; pass --include-llm only when credentials and cost are expected.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from typing import Any

import requests


FAST_TIMEOUT = 15
SLOW_TIMEOUT = 180
DATA_TIMEOUT = 300


@dataclass
class ApiIntegrationCheck:
    root_url: str
    include_llm: bool = False
    auth_token: str = ""
    trust_env_proxy: bool = False
    stats: dict[str, int] = field(default_factory=lambda: {"pass": 0, "fail": 0, "timeout": 0, "skip": 0})
    results: list[tuple[str, str, Any, str]] = field(default_factory=list)
    ids: dict[str, str] = field(default_factory=lambda: {"novel": "", "character": "", "chapter": "", "foreshadow": ""})
    _session: requests.Session | None = field(default=None, init=False, repr=False)

    @property
    def api_url(self) -> str:
        return f"{self.root_url.rstrip('/')}/api"

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        return headers

    def _client(self) -> requests.Session:
        if self._session is None:
            self._session = requests.Session()
            # Local integration checks should talk directly to localhost.
            # Some Windows/dev environments proxy localhost and return a
            # misleading 502 when the backend is not running.
            self._session.trust_env = self.trust_env_proxy
        return self._session

    def call(
        self,
        name: str,
        method: str,
        path: str,
        *,
        data: Any = None,
        timeout: int = FAST_TIMEOUT,
        expect_status: int | None = None,
        api: bool = True,
        require_success: bool = True,
    ) -> dict[str, Any]:
        base = self.api_url if api else self.root_url.rstrip("/")
        url = f"{base}{path}"
        try:
            response = self._client().request(
                method,
                url,
                json=data,
                timeout=timeout,
                headers=self._headers(),
            )
            try:
                body = response.json()
            except ValueError:
                body = {"raw": response.text[:200]}

            if expect_status is not None:
                ok = response.status_code == expect_status
            else:
                ok = response.status_code < 500
                if require_success and isinstance(body, dict):
                    ok = ok and body.get("success", True) is True

            if ok:
                self.stats["pass"] += 1
                self.results.append(("PASS", name, response.status_code, ""))
                print(f"  OK   {name} [{response.status_code}]")
            else:
                self.stats["fail"] += 1
                detail = body.get("detail", str(body)[:100]) if isinstance(body, dict) else str(body)[:100]
                self.results.append(("FAIL", name, response.status_code, detail))
                print(f"  FAIL {name} [{response.status_code}] {detail}")
            return body if isinstance(body, dict) else {}
        except requests.exceptions.Timeout:
            self.stats["timeout"] += 1
            self.results.append(("TIMEOUT", name, "T/O", ""))
            print(f"  TIMEOUT {name} [{timeout}s]")
            return {}
        except requests.RequestException as exc:
            self.stats["fail"] += 1
            self.results.append(("FAIL", name, "ERR", str(exc)[:100]))
            print(f"  ERR  {name} {exc}")
            return {}

    @staticmethod
    def section(title: str) -> None:
        print(f"\n--- {title} ---")

    def run_fast_checks(self) -> None:
        self.section("1. Health")
        self.call("GET /health", "GET", "/health", api=False)
        self.call("GET /api", "GET", "/api", api=False)

        self.section("2. Novels")
        novel = self.call(
            "POST create novel",
            "POST",
            "/novels/",
            data={
                "title": "Integration Test Novel",
                "author": "Integration Test",
                "genre": "fantasy",
                "description": "Created by scripts/api_integration_check.py",
                "target_chapters": 3,
                "chapter_length": 1200,
            },
        )
        self.ids["novel"] = (novel.get("data") or {}).get("novel_id", "")
        nid = self.ids["novel"]
        self.call("GET novel list", "GET", "/novels/")
        self.call("GET novel stats", "GET", "/novels/stats/summary")
        if nid:
            self.call("GET novel detail", "GET", f"/novels/{nid}")
            self.call("PUT novel update", "PUT", f"/novels/{nid}", data={"title": "Integration Test Novel Updated"})
            self.call("GET novel health", "GET", f"/novels/health/{nid}")

        self.section("3. Characters")
        character = self.call(
            "POST create character",
            "POST",
            "/characters/",
            data={"novel_id": nid, "name": "Lin Test", "role": "protagonist", "personality": "steady"},
        )
        self.ids["character"] = (character.get("data") or {}).get("character_id", "")
        cid = self.ids["character"]
        self.call("GET character list", "GET", f"/characters/?novel_id={nid}")
        self.call("GET character templates", "GET", "/characters/templates/list")
        self.call("GET character relationships", "GET", f"/characters/relationships/{nid}")
        if cid:
            self.call("GET character detail", "GET", f"/characters/{cid}")
            self.call("PUT character update", "PUT", f"/characters/{cid}", data={"personality": "steady and brave"})
        self.call(
            "POST batch create characters",
            "POST",
            "/characters/batch",
            data={"novel_id": nid, "characters": [{"novel_id": nid, "name": "Batch Test", "role": "supporting"}]},
        )

        self.section("4. Chapters")
        chapter = self.call(
            "POST create chapter",
            "POST",
            "/chapters/",
            data={
                "novel_id": nid,
                "chapter_number": 1,
                "title": "Chapter 1",
                "outline": "Integration outline",
                "content": "Lin Test enters the mountain gate. A bell rings. The trial begins.",
            },
        )
        self.ids["chapter"] = (chapter.get("data") or {}).get("chapter_id", "")
        chid = self.ids["chapter"]
        self.call("GET chapter list", "GET", f"/chapters/?novel_id={nid}")
        if chid:
            self.call("GET chapter detail", "GET", f"/chapters/detail/{chid}")
            self.call("PUT chapter update", "PUT", f"/chapters/detail/{chid}", data={"title": "Chapter 1 Updated"})
        self.call("PUT save outline", "PUT", f"/chapters/outlines/{nid}/2", data={"title": "Outline 2", "outline": "Second outline"})
        self.call("GET outline list", "GET", f"/chapters/outlines/{nid}")
        foreshadow = self.call(
            "POST create foreshadow",
            "POST",
            "/chapters/foreshadows",
            data={
                "novel_id": nid,
                "description": "A sealed token appears.",
                "chapter_planted": 1,
                "expected_payoff_chapter": 3,
                "importance": "medium",
            },
        )
        self.ids["foreshadow"] = (foreshadow.get("data") or {}).get("key", "")
        fkey = self.ids["foreshadow"]
        self.call("GET foreshadow list", "GET", f"/chapters/foreshadows/{nid}")
        self.call("GET urgent foreshadows", "GET", f"/chapters/foreshadows-urgent/{nid}")
        if fkey:
            self.call("PUT update foreshadow", "PUT", f"/chapters/foreshadows/{nid}/{fkey}", data={"status": "resolved"})
        self.call("GET self-check result", "GET", f"/chapters/self-check/{nid}/1")
        self.call("GET self-check list", "GET", f"/chapters/self-checks/{nid}")
        self.call("GET chapter export json", "GET", f"/chapters/export/{nid}?format=json")

        self.section("5. Presets and generator metadata")
        for path in [
            "/presets/all",
            "/presets/genres",
            "/presets/writing-styles",
            "/presets/plot-structures",
            "/presets/thrill-density",
            "/presets/quality-thresholds",
            "/presets/export-formats",
            "/generator/presets",
            "/generator/tasks",
            "/generator/checkpoints",
            "/generator/director/input-types",
            "/generator/director/suggestions",
        ]:
            self.call(f"GET {path}", "GET", path)

    def run_llm_checks(self) -> None:
        if not self.include_llm:
            self.stats["skip"] += 1
            print("\n--- LLM checks skipped; pass --include-llm to run them ---")
            return

        nid = self.ids["novel"]
        self.section("6. LLM checks")
        self.call("GET AI genre list", "GET", "/ai/genre-list", timeout=SLOW_TIMEOUT)
        self.call("GET AI genre rules", "GET", "/ai/genre-rules/fantasy", timeout=SLOW_TIMEOUT)
        self.call(
            "POST AI summarize",
            "POST",
            "/ai/summarize",
            data={"text": "Integration test text. " * 30, "summary_type": "plot"},
            timeout=SLOW_TIMEOUT,
        )
        if nid:
            self.call(
                "POST AI generate outline",
                "POST",
                "/ai/generate-outline",
                data={"genre": "fantasy", "title": "Integration", "total_chapters": 3, "description": "Integration"},
                timeout=DATA_TIMEOUT,
            )

    def cleanup(self) -> None:
        self.section("Cleanup")
        cid = self.ids.get("character")
        nid = self.ids.get("novel")
        if cid:
            self.call("DELETE character", "DELETE", f"/characters/{cid}", require_success=False)
        if nid:
            self.call("DELETE novel", "DELETE", f"/novels/{nid}", require_success=False)

    def summary(self) -> int:
        total = sum(self.stats.values())
        print(f"\n{'=' * 70}")
        print("API integration check summary")
        print(f"{'=' * 70}")
        print(f"  Total:   {total}")
        print(f"  Passed:  {self.stats['pass']}")
        print(f"  Failed:  {self.stats['fail']}")
        print(f"  Timeout: {self.stats['timeout']}")
        print(f"  Skipped: {self.stats['skip']}")
        if self.stats["fail"] or self.stats["timeout"]:
            print("\nFailures/timeouts:")
            for status, name, code, detail in self.results:
                if status in {"FAIL", "TIMEOUT"}:
                    print(f"  [{status}][{code}] {name} {detail}")
        return 1 if self.stats["fail"] or self.stats["timeout"] else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run live API integration checks against a running backend.")
    parser.add_argument("--root-url", default="http://127.0.0.1:8000", help="Backend root URL, not the /api URL.")
    parser.add_argument("--include-llm", action="store_true", help="Run endpoints that may call real LLM providers.")
    parser.add_argument("--auth-token", default="", help="Bearer token when AUTH_TOKEN is enabled.")
    parser.add_argument(
        "--trust-env-proxy",
        action="store_true",
        help="Allow requests to use proxy settings from the environment. Disabled by default for localhost checks.",
    )
    args = parser.parse_args(argv)

    check = ApiIntegrationCheck(
        root_url=args.root_url,
        include_llm=args.include_llm,
        auth_token=args.auth_token,
        trust_env_proxy=args.trust_env_proxy,
    )
    try:
        check.run_fast_checks()
        check.run_llm_checks()
    finally:
        check.cleanup()
    return check.summary()


if __name__ == "__main__":
    raise SystemExit(main())
