"""Install AutoTrimmer HTTP replay when explicitly enabled."""
import os
import sys


if os.environ.get("AUTO_TRIMMER_HTTP_REPLAY") == "1":
    try:
        import autotrim_http_replay

        autotrim_http_replay.install()
    except Exception as exc:  # pragma: no cover - startup guard for Lambda logs
        print(
            "[AUTO_TRIM][HTTP_REPLAY_ERROR] "
            + repr(exc),
            file=sys.stderr,
        )
        if os.environ.get("AUTO_TRIMMER_HTTP_REPLAY_STRICT", "1") != "0":
            raise
