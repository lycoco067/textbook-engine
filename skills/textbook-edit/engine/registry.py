"""룰 레지스트리 — 모든 룰에 id·출처·분류·검사 방식을 붙인다.

kind  auto   기계가 확정한다. 건수 0 = "0건(확인함)".
      heur   기계가 후보를 뽑는다. 사람·에이전트가 판정(건수 = 후보 수).
      agent  판단 룰. 기계 검사 없음. 에이전트가 장마다 "적용/0건(확인함)"을 보고한다.
sev   block  남으면 렌더·완료 불가   warn  보고에 올림   review  후보
cat   문구 구조 표기 디자인 교리 집필
phase 집필(쓰면서) 교정 렌더
RULE 2: 사용자가 고친 것은 같은 날 여기에 룰 한 줄 + 해당 rules/*.md 에 합친다(rules/00_INDEX 방식).
"""
from dataclasses import dataclass
from typing import Callable, Optional

import textcheck as T
import textcheck2 as T2


@dataclass
class Rule:
    id: str
    name: str
    src: str
    cat: str
    kind: str
    sev: str
    phase: str
    fn: Optional[Callable] = None


R = Rule
RULES = [
    # ── 문구: 존댓말·어미 (41, 40-13-2) ──
    R("P01", "본문 존댓말 100%", "41 §3", "문구", "auto", "block", "집필·교정", T.c_honorific),
    R("P02", "본문 `~다.` 종결(반말) 자리", "41 §3·§6", "문구", "heur", "warn", "교정", T.c_banmal_end),
    R("P03", "반말·추임새(말이야·그니까·자 여기)", "41 §3 여전히 금지", "문구", "auto", "block", "집필·교정", T.c_banmal_word),
    R("P04", "같은 종결어미 3연속", "40 원칙 13-2", "문구", "heur", "warn", "교정", T.c_same_ending3),
    R("P05", "해요체 한 문단 3문장 초과", "41 §3 어미", "문구", "heur", "warn", "교정", T.c_yo3),
    R("P06", "질문 `~ㅂ니까./~ㄹ까요.` → `?`", "50 R2", "표기", "auto", "block", "집필·교정", T.c_question_mark),
    R("P07", "수사의문 3연속", "50 R2-b", "표기", "heur", "warn", "집필·교정", T.c_rhetorical3),
    R("P08", "구어·번역투·늘림말·추측어미·잉여 부사", "40 §3 금지", "문구", "heur", "warn", "집필·교정", T.c_colloq),
    R("P09", "책 용어(제N강·이 강의는·이 시간에)", "50 책 용어", "표기", "auto", "block", "집필·교정", T.c_bookterm),
    R("P10", "금지 표기(용어집 전 책 범위)", "12 금지 표기", "표기", "auto", "block", "집필·교정", T.c_term_guard),
    R("P11", "성구 범위 `-` → `~`", "50 표기", "표기", "auto", "block", "렌더", T.c_range),
    R("P12", "작업 표시 잔여 `(삭제)` `[판독`", "30·proof_gate", "표기", "auto", "block", "렌더", T.c_leftover),
    R("P13", "굵게 `**` 짝", "proof_gate", "표기", "auto", "block", "렌더", T.c_bold_pair),
    R("P14", "한자 괄호(이명동음 제외)", "50 R7", "표기", "auto", "block", "교정", T.c_hanja_paren),
    R("P15", "원어 병기: 굵은 말·표 밖 헬라어·히브리어 괄호", "50 R7", "표기", "auto", "block", "교정", T.c_origword),
    R("P16", "띄어쓰기(기호 앞 공백·이중 공백)", "40 13-2", "표기", "auto", "warn", "교정", T.c_spacing),
    R("P17", "조사 반복 `로…로`", "20 R6", "문구", "heur", "review", "교정", T.c_josa_repeat),
    R("P18", "짧은 문장 연속(이음 후보)", "20 R1", "문구", "heur", "review", "교정", T.c_short_run),
    R("P19", "연결만 하는 문장", "20 R1-2", "문구", "heur", "review", "교정", T.c_connector_only),
    R("P20", "방향 없는 대조(다릅니다)", "20 R1-3", "문구", "heur", "review", "교정", T.c_dirless_contrast),
    R("P21", "만연체(120자 초과 문장)", "40 원칙 8·금지", "문구", "heur", "review", "교정", T.c_long_sentence),
    R("P22", "질문 직후 답(한 박자 뒤로)", "20 R4", "문구", "heur", "review", "교정", T.c_qa_adjacent),
    R("P23", "원어 언급 문장에 원어 글자 빠짐", "13 원어집", "표기", "heur", "warn", "교정", T.c_orig_missing),
    # ── 구조·지면 ──
    R("S01", "본문 불릿·번호목록(요약 구역 제외)", "20 R10", "구조", "auto", "block", "집필·교정", T.c_bullets),
    R("S02", "장 제목 `# 제N장 ·` 한 줄", "60·verify_book", "구조", "auto", "block", "집필", T.c_head1),
    R("S03", "소제목 `## N.` 연속 번호", "20 R5", "구조", "auto", "block", "집필·교정", T.c_h2_seq),
    R("S04", "장 끝 `한눈에 보기 (요약)` 유지", "60·50 사용자결정 10-30", "구조", "auto", "warn", "집필", T.c_summary_sec),
    R("S05", "본문 구분선 `---` 금지(새 원고, 렌더는 CSS가 숨김)", "50 디자인", "디자인", "auto", "warn", "집필·교정", T.c_hr),
    R("S06", "도식 박스(``` 안 상자 문자) 금지", "60 도식 박스 금지", "디자인", "auto", "block", "집필·교정", T.c_diagram_box),
    R("S07", "형광펜 4~6곳·한 문장·인용/제목/표 밖", "50 형광펜", "디자인", "auto", "warn", "교정", T.c_mark),
    R("S08", "단락 5문장 초과", "50 단락 나누기", "디자인", "auto", "warn", "교정", T.c_para_len),
    R("S09", "성구 본문 인용 → `>` 말씀 블록 후보", "50 말씀 블록", "표기", "heur", "review", "교정", T.c_verse_quote),
    R("S10", "그림 경로 `../assets/`·타임스탬프", "verify_book", "구조", "auto", "block", "집필", T.c_image_path),
    R("S11", "칠판 파일 존재", "verify_book", "구조", "auto", "block", "집필", "image_exists"),
    # ── 30 저자 패턴 ──
    R("W01", "하나님·예수님 주어는 `~께서`", "30 §1", "문구", "heur", "review", "교정", T2.w01_subject_kkeseo),
    R("W02", "저자 고정 표기(30 §4 표를 그대로 읽음)", "30 §4", "표기", "heur", "warn", "교정", T2.w02_fixed_notation),
    R("W03", "거친 지시어(이거·그거·이게)", "30 §5", "문구", "auto", "warn", "집필·교정", T2.w03_deictic_slang),
    R("W04", "근거 성구 괄호 밀도(천자당 1.0 이상)", "30 §3", "문구", "heur", "review", "교정", T2.w04_ref_density),
    R("W05", "절기 이름 첫 등장에 날짜 괄호", "30 §8", "표기", "heur", "review", "교정", T2.w05_festival_date),
    R("W06", "숫자·연대 확인 후보(보고용)", "30 §9", "문구", "heur", "review", "교정", T2.w06_number_check),
    R("W07", "표 빈 칸", "30 §10", "구조", "auto", "warn", "교정", T2.w07_table_empty),
    R("W08", "구원 맨말(영혼/육체 구분 없음)", "30 §12", "문구", "heur", "review", "교정", T2.w08_bare_salvation),
    R("W09", "삭제 후보(공감 독백·양해·실명·평가)", "30 §13", "문구", "heur", "review", "교정", T2.w09_delete_candidates),
    R("W12", "연설체 말(산통·헛방 같은 속된 관용구)", "40 연설체", "문구", "heur", "review", "집필·교정", T2.w12_speech_idiom),
    R("X01", "`차례대로·각각 a, b, c`로 뒤에서 짝 맞추기", "42 E1", "문구", "heur", "review", "집필·교정", T2.e01_order_pairing),
    R("X04", "굵은 글씨가 동사 활용에서 끊김(**끌어오는지**를)", "42 E4", "표기", "heur", "review", "집필·교정", T2.e04_bold_verb_cut),
    R("X07", "뜬금없는 `자리`(한 문장 2번↑)", "42 E7", "문구", "heur", "review", "집필·교정", T2.e07_vague_jari),
    R("X08", "`~자, ~자` 나열 뒤 `갈라집니다`", "42 E8", "문구", "heur", "review", "집필·교정", T2.e08_split_after_list),
    R("W10", "새로 만든 요약 문장 `곧 ~`", "30 §13 끝", "문구", "heur", "review", "교정", T2.w10_new_summary),
    R("W11", "설명형 `~것입니다` 한 단락 3회↑", "30 §6 균형", "문구", "auto", "warn", "교정", T2.w11_geosip3),
    # ── 40 문체 원칙 ──
    R("F01", "끝-첫 사슬 끊긴 단락(원칙 1)", "40 원칙 1", "문구", "heur", "review", "교정", T2.f01_chain),
    R("F02", "문장 끝에 출처·부연(원칙 2)", "40 원칙 2", "문구", "heur", "review", "교정", T2.f02_end_stress),
    R("F03", "단락 주어 세로 읽기 불일치(원칙 3·5)", "40 원칙 3·5", "문구", "heur", "review", "교정", T2.f03_subject_chain),
    R("F04", "주어-동사 간격(원칙 4)", "40 원칙 4", "문구", "heur", "review", "교정", T2.f04_subj_verb_gap),
    R("F05", "명사 연쇄·`-적`·`에 대한/관한`(원칙 6)", "40 원칙 6·§3", "문구", "heur", "review", "교정", T2.f05_nominal),
    R("F06", "접속사로 시작하는 문장 과반(원칙 7)", "40 원칙 7", "문구", "heur", "review", "교정", T2.f06_conj_heavy),
    R("F07", "50자 이상 문장 3연속(원칙 8)", "40 원칙 8", "문구", "heur", "review", "교정", T2.f07_long_run),
    R("F08", "같은 지시어 3연속(원칙 9)", "40 원칙 9", "문구", "heur", "review", "교정", T2.f08_deictic3),
    R("F09", "단락 첫 문장이 접속사·질문(원칙 10 두괄식)", "40 원칙 10", "구조", "heur", "review", "교정", T2.f09_topic_first),
    R("F10", "앞 단락 키워드를 안 받는 단락(원칙 11)", "40 원칙 11", "구조", "heur", "review", "교정", T2.f10_keyword_link),
    R("F11", "같은 전환어 한 단락 3회↑(원칙 12)", "40 원칙 12", "문구", "heur", "review", "교정", T2.f11_same_transition),
    R("F12", "연결어미 4회↑ 만연체", "40 §3 만연체", "문구", "heur", "review", "교정", T2.f12_run_on),
    R("F13", "소제목을 첫 문장에서 되풀이", "40 §3 의미 변형", "구조", "heur", "review", "교정", T2.f13_title_repeat),
    R("F14", "예고 문장 + 질문 중복", "40 §3 의미 변형", "문구", "heur", "review", "교정", T2.f14_announce_question),
    R("F15", "`A가 아니라 B입니다` 대비 구문", "40 §3 의미 변형", "문구", "heur", "review", "교정", T2.f15_not_but),
    R("F16", "정의문 닫기(`~사건이다·~는 것이다·~가리킨다`)", "35 정의", "문구", "heur", "review", "교정", T2.f16_definition),
    # ── 50·60 지면·집필 규격 ──
    R("S12", "말씀 블록 마지막 줄 `> — 출처`", "50 말씀 블록", "디자인", "auto", "warn", "집필·교정", T2.s12_verse_source),
    R("S13", "그림 캡션 금지(`![설명]` 대괄호 비움)", "60 칠판 작도", "디자인", "auto", "block", "집필·교정", T2.s13_caption),
    R("S14", "말씀 블록 `>` 바로 뒤 빈 줄(목록·문단이 블록으로 빨려 듦)", "50 말씀 블록", "디자인", "auto", "block", "집필·교정", T2.s14_quote_adjacent),
    R("S15", "프런트매터 필수 키 6개", "60 출력물 A", "구조", "auto", "warn", "집필", T2.s15_frontmatter),
    R("S17", "소제목 5~9개", "60 출력물 A", "구조", "auto", "warn", "집필", T2.s17_h2_count),
]

# 파일 단위 외부 가드(스크립트 실행, 건수는 종료 코드·출력으로)
EXTERNAL = [
    ("E01", "교리가드(절기 날짜·순서·금지 짝)", "10 §뼈대교리", "교리", "block", "scripts/doctrine_guard.py", "chapters"),
    ("E02", "보존가드(인용·구조·장절·굵은어, --before 필요)", "15", "교리", "block", "scripts/preserve_guard.py", "before"),
    ("E03", "글자 불변(읽힘 마감, --base 필요)", "50 읽힘 마감", "디자인", "block", "scripts/text_unchanged.py", "base"),
]

# 판단 룰: 기계 검사 없음. 에이전트가 장 보고에 항목별 적용 건수를 적는다.
import agent_rules as AR

AGENT = AR.tuples()  # 판단 룰 명세는 agent_rules.py (찾는 것·고치는 법·지킬 선·근거 후보·보고 양식)


def by_id(i):
    return next((r for r in RULES if r.id == i), None)
