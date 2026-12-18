"""교재 제작 파이프라인 정의(textbook-maker 단계 0~9)와 책 폴더 상태 판정.

각 단계: id, 이름, 게이트(🚦), 산출물 존재 검사, 실행 도구, 읽을 룰. 상태는 파일로만 판정한다(추측 금지).
"""
import re
from pathlib import Path

ENGINE = Path(".claude/skills/textbook-render")


def _n(p):
    return len(list(Path(p).glob("*"))) if Path(p).exists() else 0


def toc_count(book):
    p = book / "목차.md"
    if not p.exists():
        return 0
    return sum(1 for l in p.read_text(encoding="utf-8").splitlines() if re.match(r"\|\s*\d+\s*\|", l))


def chapters(book):
    return sorted(f for f in (book / "chapters").glob("[0-9][0-9]_*.md") if ".proof" not in f.name and ".lint" not in f.name)


def pdfs(book):
    return sorted(book.glob("*.pdf")) + sorted(book.glob("_흑백고딕/*.pdf")) + sorted(book.glob("장별/*.pdf"))


# (id, 이름, 게이트, 룰/도구, 판정 함수(book)->(상태, 근거))
def _s0(b):
    ok = (b / "book.conf").exists() and (b / "chapters").is_dir()
    return ok, "book.conf·chapters/" if ok else "book.conf 또는 chapters/ 없음"


def _s1(b):
    ok = (b / "00_소스목록.md").exists()
    return ok, "00_소스목록.md" if ok else "없음 (textbook-source)"


def _s2(b):
    k = max(_n(b / "txt"), _n(b / "md"))
    return k > 0, f"원고 {k}개" if k else "txt/·md/ 비어 있음"


def _s3(b):
    k = toc_count(b)
    return k > 0, f"목차 {k}장" if k else "목차.md 없음"


def _s4(b):
    c, t = len(chapters(b)), toc_count(b)
    return c > 0 and (t == 0 or c >= t), f"장 {c}/{t}"


def _s5(b):
    return None, "engine check 결과로 판정(block 0건)"


def _s6(b):
    ok = (b / "_edit" / "report.md").exists()
    return ok, "_edit/report.md" if ok else "교정 도장 없음 (proof_gate 차단)"


def _s7(b):
    p = pdfs(b)
    return bool(p), f"{p[-1].name}" if p else "PDF 없음"


def _s8(b):
    ok = (b / "_edit" / "cross_plan.md").exists()
    return ok, "_edit/cross_plan.md" if ok else "중복 계획표 없음"


def _s9(b):
    k = _n(b / "_edit")
    return k > 0, "_edit/ 기록 있음" if k else "기록 없음"


STAGES = [
    ("0", "프로젝트 뼈대·규약 로드", "", "book.conf.example → book.conf, rules/00_INDEX 전부 읽기", _s0),
    ("1", "목록 확정", "🚦1", "textbook-source → 00_소스목록.md, 사전 중복 제거", _s1),
    ("2", "원고 확보", "", "자막 우선, 없을 때만 mlx-whisper 재전사 (stt/run.sh)", _s2),
    ("3", "목차 설계", "🚦2", "부 구성·중복·회원 콘텐츠·부록 위치 → 목차.md", _s3),
    ("4", "부 단위 병렬 집필", "", "60_writing-spec + 룰 10~50 (교정을 한 번 돌린 상태로 쓴다), 동시 최대 3", _s4),
    ("5", "장별 마감 루프", "", "engine check (집필 phase 룰) block 0건", _s5),
    ("6", "교정 2회차·칠판·통독(6.5 교정 스킬 필수)", "", "textbook-edit SKILL 워크플로우 1~7", _s6),
    ("7", "앞뒤부속 + 2패스 렌더 + 실측 검수", "", "engine render (관문→render_book.sh), engine check --pdf", _s7),
    ("8", "중복 정리", "🚦3", "70_repetition, _edit/cross_plan.md, 룰로 안 갈린 것만 사용자에게", _s8),
    ("9", "교정 반영 루프", "", "장 단독 렌더(render_chapter.sh)로 확인, 묶음 끝에 통합 1회", _s9),
]
