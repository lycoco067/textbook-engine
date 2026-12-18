#!/usr/bin/env python3
"""공용 설정 로더 — 모든 스크립트가 여기서 ROOT 와 book.conf 값을 가져온다.

책 프로젝트 경로는 환경변수 BOOK_ROOT 로 받는다(없으면 현재 디렉터리). 이렇게 해야
스크립트 본체는 스킬 디렉터리에 그대로 두고 `BOOK_ROOT=/path/to/book` 만 바꿔
여러 책 프로젝트에 재사용할 수 있다.

book.conf 는 셸이 그대로 `source` 할 수 있는 `KEY="value"` 형식이라(render_book.sh 가
직접 source 한다), 이 파일은 그 형식만 파싱한다 — YAML/INI 파서를 새로 끌어오지 않는다.
줄 끝에 `# 주석`을 붙여도 되고(따옴표 밖에서만 주석으로 인식되는 건 bash 와 동일하게
정규식으로 흉내만 낸다), 값이 비어 있으면(`KEY=""`) 빈 문자열을 돌려준다.
"""
import os
import re
from pathlib import Path

ROOT = Path(os.environ.get("BOOK_ROOT") or Path.cwd())

_CONF_LINE = re.compile(r'^([A-Z_][A-Z0-9_]*)\s*=\s*"(.*)"\s*(?:#.*)?$')


def _load_conf() -> dict:
    path = ROOT / "book.conf"
    out = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = _CONF_LINE.match(line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


_CONF = _load_conf()


def conf(key: str, default: str = "") -> str:
    """book.conf 의 KEY 값을 돌려준다. 파일이 없거나 키가 없으면 default."""
    return _CONF.get(key, default)
