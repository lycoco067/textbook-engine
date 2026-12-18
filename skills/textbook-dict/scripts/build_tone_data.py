#!/usr/bin/env python3
"""정본 4권 손교정 쌍 → 말투 상황별 데이터 + 집계 (35_tone-dictionary 재료).

사용: python3 -I .claude/skills/textbook-dict/scripts/build_tone_data.py
입력(읽기만):
  claudedocs/{마귀론,종말론,구원론,계시록}/교정_비교/parts/chunk_*.json   items[].before/after/q
  claudedocs/종말론/교정_비교/검수보드/요청_건.json                         2차 요청(12-06, 지시 글)
  claudedocs/계시록/교정_비교/검수보드/초록_건.json                         2차 초록(12-04, 지시 글)
출력:
  .claude/skills/textbook-dict/assets/dictionary/tone-by-situation_canon4.jsonl   쌍 하나 = 한 줄
  .claude/skills/textbook-dict/assets/dictionary/tone-by-situation_summary.md         상황 × 방향 × 책 건수와 대표 쌍
원고(chapters/)는 읽지도 diff하지도 않는다. 분류는 아래 규칙표 그대로라 다시 돌리면 같은 결과가 나온다.
"""
import collections, difflib, glob, json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
CD = os.path.join(ROOT, 'claudedocs')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', '사전')
BOOKS = ['마귀론', '종말론', '구원론', '계시록']          # 35번 표 열 순서(마·종·구·계)
AB = {'마귀론': '마', '종말론': '종', '구원론': '구', '계시록': '계'}

# ---------- 낱말 목록 (손교정에서 저자가 실제로 넣은 말 위주, 30번 7절·부사 절) ----------
ADV = set('''바로 결국 실제로 직접 미리 모든 모두 이미 드디어 비로소 도리어 절대 절대로 결코 전혀 반드시 오직 항상 또다시 다시
정확히 온전히 친히 자동으로 일단 원래 앞으로 이제부터라도 제한적으로 주로 자세히 더 이상 스스로 함께 계속 끝까지 영원히
분명히 확실히 완전히 특히 마침내 곧바로 즉시 먼저 차례대로 골고루 따로 철저히 똑같이 그대로 미처 더욱 가장 아예 정말로
본격적으로 적극적으로 반드시 영원토록 세세토록 동시에 결단코 조금도 하나도 오로지 단지 다만 이미 모조리 전부 다 또 꼭
살아서 실제 진정으로 근본적으로 필연적으로 영적으로 육적으로 확실하게 정확하게 분명하게 철저하게 온전하게 완벽하게'''.split())
CONN = set('''그러므로 따라서 이와 그래서 그러나 하지만 그런데 또한 이때 이때에 결국 그러면 왜냐하면 그리고 이처럼 이렇게 그렇다면
그러니 그러니까 다시 말해 즉 곧 만약에 만약 만일 예를 이같이 위와 반면에 그럼에도 동시에 이로써 그다음 다음으로 이후로
이에 그때 그때에 그리하여 이는 이것은'''.split())
SYMBOL = re.compile(r'상징적|비유적|예언적|예표적|예표|모형|의인화')
COLLOQ = set('이제 뭐 막 좀 그냥 정말 진짜 굉장히 되게 자 여러분 그죠 있잖아요 말이죠 거예요 거죠 얘기 걸 이렇게 저렇게 그렇게 사실 아주'.split())
DEMO = re.compile(r'^(이\s?같은|이와\s?같은|이러한|그러한|이런|그런)$')
VERSE = re.compile(r'(창|출|레|민|신|수|삿|룻|삼상|삼하|왕상|왕하|대상|대하|스|느|에|욥|시|잠|전|아|사|렘|애|겔|단|호|욜|암|옵|욘|미|나|합|습|학|슥|말|마|막|눅|요|행|롬|고전|고후|갈|엡|빌|골|살전|살후|딤전|딤후|딛|몬|히|약|벧전|벧후|요일|요이|요삼|유|계)\s?\d+[:장]\s?\d*|\d+\s?절')
ORIG = re.compile(r'[Ͱ-Ͽἀ-῿֐-׿]|스트롱|\d{3,4}\s?번|원어')
STRIP = lambda s: re.sub(r'<[^>]+>|\*\*|__|\*', '', s or '').strip()
KEY = lambda t: re.sub(r'[^0-9A-Za-z가-힣Ͱ-Ͽἀ-῿֐-׿]', '', t)
SENTS = lambda s: [x for x in re.split(r'(?<=[.?!])\s+', s.strip()) if KEY(x)]

# 방향 → (30/40 번호). 35번 표의 오른쪽 칸.
REF = {
    '부사 얹기': '30-7·30-부사', '이음말': '30-7', '구체어로': '30-짝', '짝 항 같은 꼴': '30-짝',
    '설명형 "~는 것이다"': '30-6', '근거형 "~기 때문이다"': '30-6', '당위 "~해야 한다"': '30-6', '조건 "~야만이"': '30-6',
    '"~로 본다"로 닫기': '30-6', '명사로 닫기 "~사건이다"': '30-12', '곁가지 삭제': '30-13', '두 문장 합침': '40 §2',
    '긴 문장 쪼갬': '40-8', '구어 → 책말': '40 §3', '물음 처리': '40 §3', '지시어 "이 같은"': '40-9',
    '비유·상징 표지 "상징적으로"': '30-짝', '수식·병렬 항 덜기': '30-짝', '예화에 수단·상태 보탬': '30-짝',
    '결과절로 이어 닫기': '30-짝', '"이명동음"으로 묶기': '30-5', '한정 "~만·~뿐"': '30-부사',
    '예고 문장 덧붙임': '40-11',
}

# ---------- 상황 ----------
def situation(text, mark=None, added=''):
    """before 문장(없으면 after)이 단락에서 맡은 자리. (상황, 세부)
    added = 저자가 넣은 말. 강조·권면·물음은 저자가 그 꼴로 고친 자리도 그 칸으로 본다."""
    t = STRIP(text)
    ta = t + ' ' + added
    if t.startswith('|') or ' | ' in t: return '기타', '표'
    if re.match(r'^(#+\s|\d+\.\s|[①-⑳]|[-•]\s)', t) and len(t) < 45: return '기타', '제목·목록'
    if t.startswith('>') or (re.match(r'^["“]', t) and VERSE.search(t[-25:])): return '기타', '박스·인용'
    ss = SENTS(t) or [t]
    last = ss[-1]
    if re.search(r'\?|[까가]\s*\.?$|는가[.?]?$|ㄴ가|습니까|을까|ㄹ까|인가\.?$', last) or re.search(r'\?', t):
        return '질문', '물음'
    if re.search(r'이 장|이번 장|이 절에서|여기서는|여기서부터|살펴보|살펴본다|알아보|다룬다|다루겠|다루어|보겠습니다|볼 것이다|시작하겠|정리해 보', t):
        return '도입', '범위 잡기'
    if re.search(r'주장|가르치|가르친다|오해|착각|잘못 (알|가르|믿|해석)|이단|신학자|신학교|교단|교파|흔히|많은 (사람|교회|목회자|성도)|대부분의|대개|어떤 (이|사람)|사람들은|복음교회|세대주의|전천년|무천년|라고들|고 하지만|다고 하지만', t):
        if re.search(r'아니|틀|잘못|어불성설|착각|오해|못', t): return '반론', '반박'
        return '반론', '남의 주장 소개'
    if re.search(r'해야 (한다|합니다|할)|하여야|야 할 것|해야만 한다|하라[.\s"」]|하십시오|합시다|바랍니다|하자\.|준비하(라|자|십시오)|깨어 있(어야|으라)|명심', ta):
        return '권면', '본문 안 권면'
    if re.match(r'^(그러면|그렇다면|이제|다음으로|다음은|그럼|한편|이번에는|이와 같이|이처럼|이렇듯|여기서|그런데|자,)', t):
        return '전환', '앞 내용 받아 넘기기'
    if re.search(r'결코|절대|전혀|반드시|오직|틀림없|분명히|핵심|무엇보다|야만|밖에 없|뿐이다|뿐입니다|만이 |유일|가장|전무후무', ta):
        if re.search(r'아니|없|못|않', ta): return '강조', '부정 단정'
        return '강조', '긍정 단정'
    if re.search(r'상징|비유|예표|모형|그림자|실체|이명동음', t): return '정의', '상징·예표 풀이'
    if re.search(r'이란 |란 |라는 (말|것|뜻|이름)|뜻(이다|입니다|한다|합니다|이)|의미|가리킨|가리키는|이름|부른다|부릅니다|일컫|말한다\.|말합니다\.|곧 |즉 |정의', t):
        return '정의', '용어 뜻풀이'
    if re.search(r'예를 들|예컨대|가령|비유하자면|마치|처럼 |듯이|듯,|만약에|만일', t): return '기타', '예화'
    if VERSE.search(t) or re.search(r'성경은|성경이|말씀하|기록|하셨|하시니|이르시', t): return '논증', '성구 근거'
    if re.search(r'때문|그러므로|따라서|왜냐|그래서|그러니|이로 보건대|결국', t): return '논증', '인과·추론'
    if len(ss) == 1 and len(t) <= 50 and re.search(r'(이다|입니다|다)\.?$', t) and re.search(r'[은는]\s', t):
        return '정의', '짧은 단정'
    return '논증', '서술'

# ---------- 덩어리(hunk) 분류 ----------
def polite_only(a, b):
    """어미만 ~다 ↔ ~니다/~요로 바뀌었나"""
    a, b = KEY(a), KEY(b)
    if not a or not b or a == b: return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]: i += 1
    ta, tb = a[i:], b[i:]
    hon = re.compile(r'(니다|요|세요|십시오|습니까|ㅂ니다)$')
    return (len(ta) <= 4 and len(tb) <= 5 and (bool(hon.search(b)) != bool(hon.search(a)))
            and (a.endswith('다') or a.endswith('요')) and (b.endswith('다') or b.endswith('요')))


def typo_like(a, b):
    a, b = KEY(a), KEY(b)
    if not a or not b: return False
    if len(a) != len(b) or len(a) < 2: return False
    diff = [i for i in range(len(a)) if a[i] != b[i]]
    return 0 < len(diff) <= (1 if len(a) <= 4 else 2) and diff[-1] < len(a) - 1


ENDINGS = [
    ('근거형 "~기 때문이다"', r'때문(이다|입니다|이에요|이지요|이라)'),
    ('당위 "~해야 한다"', r'야 (한다|합니다|할 것|해요)|여야'),
    ('조건 "~야만이"', r'야만'),
    ('명사로 닫기 "~사건이다"', r'사건(이다|입니다|이에요)'),
    ('"~을 가리킨다·~라 한다"로 닫기', r'가리(킨다|킵니다|켜요|키는 것)|(이)?라(고)? (한다|합니다)|말한다|말합니다'),
    ('"~수가 있다·~게 된다"로 닫기', r'수가 (있|없)|게 (된다|됩니다|되는)'),
    ('"~로 본다"로 닫기', r'(으)?로 (본다|봅니다)|것으로 (본|봅)'),
    ('보조동사 "~하여 주신다"', r'(하여|해|어|아) 주(신|시|셨)'),
    ('설명형 "~는 것이다"', r'것(이다|입니다|이에요|이지요)'),
    ('물음 처리', r'겠는가|수 있겠|\?|까\.?$'),
]


def hunk_dir(dels, ins, prev, nxt, ctx_sit, after_full, before_full):
    """덩어리 하나 → (종류, 방향)"""
    d, i = ' '.join(dels), ' '.join(ins)
    dk, ik = KEY(d), KEY(i)
    if dk == ik: return '표기', '띄어쓰기·부호'
    if dels and ins and polite_only(d, i): return '높임', '어미 높임'
    nd, ni = re.findall(r'\d+', d), re.findall(r'\d+', i)
    if ins and VERSE.search(i) and not VERSE.search(d):
        return '내용보강', '30-3 근거 성구'
    if ins and ORIG.search(i) and not ORIG.search(d): return '원어', '13 원어'
    if dels and ins and nd != ni and (nd or ni): return '사실정정', '숫자·장절'
    if not dels:                                     # 넣기만
        toks = [KEY(t) for t in ins]
        sent_start = prev is None or re.search(r'[.?!]$', prev or '')
        if all(t in ADV for t in toks) and len(toks) <= 3: return '표현', '부사 얹기'
        if len(toks) <= 2 and (nxt is None or re.search(r'[.?!]$', i)):
            for name, pat in ENDINGS:
                if name != '물음 처리' and re.search(pat, i): return '표현', name
        if sent_start and toks and (toks[0] in CONN or ' '.join(toks[:2]) in ('이와 같이', '위와 같이', '다시 말해', '예를 들어')) and len(toks) <= 3:
            return '표현', '이음말'
        if toks and toks[0] in CONN and len(toks) <= 2: return '표현', '이음말'
        if DEMO.match(i.strip()): return '표현', '지시어 "이 같은"'
        if SYMBOL.search(i) and len(toks) <= 2: return '표현', '비유·상징 표지 "상징적으로"'
        if '이명동음' in i: return '표현', '"이명동음"으로 묶기'
        if re.search(r'주장', i): return '표현', '남의 주장 표지 "~고 주장한다"'
        if re.search(r'대개|대부분', i) and len(toks) <= 2: return '표현', '완곡 "대개의·~아닐 수가 있다"'
        if re.search(r'어불성설|엉터리|말도 안|맞지 않', i): return '표현', '남의 주장에 평가어 "어불성설"'
        if toks == ['사건'] or (len(toks) == 1 and toks[0].startswith('사건')): return '표현', '명사로 닫기 "~사건이다"'
        if len(toks) == 1 and prev and nxt is not None and KEY(prev)[:1] == toks[0][:1] and abs(len(KEY(prev)) - len(toks[0])) <= 1:
            return '표현', '같은 뜻 말 겹침 "교단 교파"'
        if sent_start and len(toks) >= 4:
            if re.search(r'살펴|다루|보겠|알아보|자세히', i): return '표현', '예고 문장 덧붙임'
            if re.search(r'해야|하여야|하라|합시다|하십시오', i): return '표현', '권면 문장 덧붙임'
        if len(toks) == 1 and re.search(r'(히|게|이|으로|로|서)$', toks[0]) and len(toks[0]) >= 3 and toks[0] not in ('하나님의',) and re.search(r'(적으로|히|하게|스럽게|없이)$', toks[0]):
            return '표현', '부사 얹기'
        if ctx_sit == '예화' and len(toks) <= 4: return '표현', '예화에 수단·상태 보탬'
        if re.search(r'재림|초림|삼림|때에?$|때가|시대|이방인의 때', i): return '내용보강', '30-2 때 명시'
        if re.search(r'영혼 ?구원|육체 ?구원|사건', i): return '내용보강', '30-12 구원 구분·사건 이름'
        return '내용보강', '30 수식구·내용 삽입'
    if not ins:                                      # 지우기만
        toks = [KEY(t) for t in dels]
        if all(t in COLLOQ for t in toks): return '표현', '구어 → 책말'
        if all(t in ADV for t in toks) and len(toks) <= 2: return '표현', '부사 덜기'
        if len(toks) >= 3: return '표현', '곁가지 삭제'
        return '표현', '수식·병렬 항 덜기'
    # 바꾸기
    if typo_like(d, i): return '표기', '오타·표기'
    if re.search(r'\.$', d) and len(ins) <= 3 and (re.search(r',$', i) or re.search(r'(고|며|는데|은데|인데|으며|면서|니)$', KEY(i))):
        return '표현', '두 문장 합침'
    if re.search(r'\.$', i) and len(dels) <= 3 and (re.search(r',$', d) or re.search(r'(고|며|는데|은데|인데|으며|면서)$', KEY(d))):
        return '표현', '긴 문장 쪼갬'
    a_end = i + ' ' + (nxt or '')
    for name, pat in ENDINGS:
        if re.search(pat, a_end) and not re.search(pat, d + ' ' + (nxt or '')):
            if name == '물음 처리' and not re.search(r'[?까가]', d + i): continue
            return '표현', name
    stem = re.sub(r'(은|는|이|가|을|를|의|에|에서|으로|로|와|과|도|만|이다|다)$', '', dk)
    if len(stem) >= 1 and ik.startswith(stem) and len(ik) > len(dk) and len(ins) > len(dels):
        added = ins[len(dels):] if KEY(ins[0]).startswith(stem) else ins
        return hunk_dir([], added, None, nxt, ctx_sit, after_full, before_full) if not re.search(r'\(', i) \
            else ('내용보강', '30-5 비유·용어 풀이')
    if len(stem) >= 1 and ik.startswith(stem) and re.search(r'\(', i) and not re.search(r'\(', d):
        return '내용보강', '30-5 비유·용어 풀이'
    if dk.startswith(ik) and len(ik) < len(dk) and len(ik) >= 1:
        return '표현', '수식·병렬 항 덜기'
    if ik.endswith(dk) and len(dk) >= 2 and len(ins) >= 2:
        return hunk_dir([], ins[:-len(dels)] if len(ins) > len(dels) else ins[:1], prev, None, ctx_sit, after_full, before_full)
    if re.search(r'후에|함으로써|으로써|므로', i) and not re.search(r'후에|함으로써|으로써|므로', d): return '표현', '연결어미 "~한 후에·~함으로써"'
    if re.search(r'아니라|반면|하지만|그러나|다고 해서|불구하고', i) and not re.search(r'아니라|반면|하지만|그러나|다고 해서|불구하고', d):
        return '표현', '대비·양보 구문'
    if re.search(r'이요\b|이요,', i) and '이요' not in d: return '표현', '"~이요" 나열'
    if SYMBOL.search(i) and not SYMBOL.search(d): return '표현', '비유·상징 표지 "상징적으로"'
    if re.search(r'(았|었|였)(다|습니다)', i) and not re.search(r'(았|었|였)(다|습니다)', d) and len(ins) <= 2: return '표현', '과거형'
    if all(KEY(t) in COLLOQ for t in dels): return '표현', '구어 → 책말'
    if re.search(r'에 기록된|에 기록되어', i) and '기록' not in d: return '표현', '성구 인용 꼴 "~에 기록된"'
    if len(ins) - len(dels) >= 3: return '내용보강', '30 수식구·내용 삽입'
    return '표현', '구체어로'


def analyse(before, after, ctx_sit):
    b, a = STRIP(before), STRIP(after)
    bt, at = b.split(), a.split()
    sm = difflib.SequenceMatcher(None, [KEY(t) for t in bt], [KEY(t) for t in at], autojunk=False)
    hunks = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal': continue
        prev = at[j1 - 1] if j1 > 0 else None
        nxt = at[j2] if j2 < len(at) else None
        kind, dirn = hunk_dir(bt[i1:i2], at[j1:j2], prev, nxt, ctx_sit, a, b)
        h = {'kind': kind, 'dir': dirn, 'del': ' '.join(bt[i1:i2]), 'ins': ' '.join(at[j1:j2]), 'add': []}
        if kind in ('표현', '내용보강'):
            dk = {KEY(t) for t in bt[i1:i2]}
            ik = [KEY(t) for t in at[j1:j2]]
            if dirn != '부사 얹기' and any(t in ADV and t not in dk for t in ik): h['add'].append('부사 얹기')
            sent_start = prev is None or re.search(r'[.?!]$', prev or '')
            if dirn != '이음말' and sent_start and ik and ik[0] in CONN and ik[0] not in dk: h['add'].append('이음말')
        hunks.append(h)
    # 짝 항 같은 꼴: 넣은 덩어리 둘 이상이 같은 낱말(2글자 이상)을 나눠 가짐
    ins_h = [h for h in hunks if h['ins'] and h['kind'] in ('내용보강', '표현')]
    if len(ins_h) >= 2:
        for x in range(len(ins_h)):
            for y in range(x + 1, len(ins_h)):
                tx, ty = ins_h[x]['ins'].split(), ins_h[y]['ins'].split()
                if not (len(tx) <= 12 and len(ty) <= 12 and max(len(tx), len(ty)) <= 3 * min(len(tx), len(ty))): continue
                wx = {KEY(t) for t in tx if len(KEY(t)) >= 2 and KEY(t) not in ADV and KEY(t) not in CONN}
                wy = {KEY(t) for t in ty if len(KEY(t)) >= 2 and KEY(t) not in ADV and KEY(t) not in CONN}
                if wx & wy:
                    for h in (ins_h[x], ins_h[y]):
                        h['kind'], h['dir'] = '표현', '짝 항 같은 꼴'
    sb, sa = len(SENTS(b)), len(SENTS(a))
    extra = []
    if b and a and sb > sa: extra.append('두 문장 합침')
    if b and a and sa > sb and not any(h['dir'] in ('예고 문장 덧붙임', '권면 문장 덧붙임') for h in hunks) \
            and not any(h['kind'] == '내용보강' and len(h['ins'].split()) >= 4 for h in hunks):
        extra.append('긴 문장 쪼갬')
    return hunks, extra


KIND_ORDER = ['표현', '내용보강', '원어', '표기', '높임', '사실정정']
KIND_LABEL = {'표현': '표현', '내용보강': '내용보강→30번', '원어': '원어→13번', '표기': '표기→12번',
              '높임': '높임→41번', '사실정정': '사실정정 제외', '칠판': '칠판 제외', '판독불확실': '판독불확실 제외',
              '받아쓰기': '전후 없음 제외'}


def row(book, src, photo, page, chapter, before, after, q='', mark=None):
    base = before if STRIP(before) else after
    bw = set(STRIP(before).split())
    added = ' '.join(w for w in STRIP(after).split() if w not in bw) if STRIP(before) else ''
    sit, sub = situation(base, mark, added)
    r = {'책': book, '출처': src, '쪽': page, '사진': photo, '장': chapter,
         'before': STRIP(before), 'after': STRIP(after), '상황': sit, '세부': sub, '칸': cell(sit, sub)}
    if q and '칠판' in q:
        r.update(종류=KIND_LABEL['칠판'], 방향=[], 덩어리=[]); return r
    if q and '판독 불확실' in q and not re.search(r'A=B|재판독|저자 확인|중재|사용자', q):
        r.update(종류=KIND_LABEL['판독불확실'], 방향=[], 덩어리=[]); return r
    if not STRIP(before) and not STRIP(after):
        return None
    if re.fullmatch(r'\(?\s*(삭제|지움)\s*\)?\.?', STRIP(after)): after = ''
    hunks, extra = analyse(before, after, sub)
    if not STRIP(before) and src != 'parts':                    # 2차 지시: 넣을 말만 있고 앞 글이 없음
        k = '원어' if ORIG.search(after) else '내용보강'
        r.update(종류=KIND_LABEL[k], 방향=[], 덩어리=[]); return r
    kinds = [h['kind'] for h in hunks]
    dirs = sorted({h['dir'] for h in hunks if h['kind'] == '표현'} | {d for h in hunks for d in h.get('add', [])} | set(extra))
    if any(h.get('add') for h in hunks): kinds = kinds + ['표현']
    other = sorted({h['dir'] for h in hunks if h['kind'] != '표현'})
    if not STRIP(after): dirs = ['곁가지 삭제']; kinds = ['표현']
    main = next((k for k in KIND_ORDER if k in kinds), '표현' if extra else '표기')
    r.update(종류=KIND_LABEL[main], 방향=dirs, 기타방향=other,
             덩어리=[f"{h['del'] or '∅'} → {h['ins'] or '∅'} [{'+'.join([h['dir']] + h.get('add', []))}]" for h in hunks][:8])
    r['번호'] = sorted({REF[d] for d in dirs if d in REF})
    if q: r['q'] = q[:160]
    return r


# ---------- 2차 지시(앞 글 없는 요청 글) ----------
LOC = re.compile(r'^\s*(?:(?:위에서|밑에서|아래에서)\s*)?(?:첫|둘|셋|\d+|마지막|끝)?\s*(?:번)?\s*(?:째)?\s*(?:줄|칸)\s*(?:째)?\s*(?:첫\s*단어)?\s*[~:]?\s*|^\s*(?:하단부 전체에|표[^:]*):?\s*~?\s*')


def parse_directive(text):
    """종말론 요청 글: 괄호 = 넣을 말, "A 삭제후 (B)" = 바꿈, "(A) 삭제" = 지움. 괄호 밖 글이 없으면 앞 글 없는 넣기."""
    out = []
    for seg in re.split(r'\s+/\s+', text):
        s = LOC.sub('', seg).strip(' ~')
        s = re.sub(r'\s*(로\s?수정|으로\s?수정)$', '', s).strip(' ~')
        if not s: continue
        if '괄호' in s or '오타' in s:
            out.append(('', re.sub(r'\s*(괄호 추가삽입|오타수정)', '', s), '표기')); continue
        m3 = re.search(r'(.+?)\s*삭제\s*\(([^()]+)\)\s*로?', s)
        if m3: out.append((m3.group(1).strip(), m3.group(2).strip(), None)); continue
        m = re.search(r'(.+?)\s*삭제\s*후\s*~?\s*\(([^()]+?)\)', s)
        if m and '(' not in m.group(1): out.append((m.group(1).strip(), m.group(2).strip(), None)); continue
        m2 = re.search(r'(\S+(?:\s\S+)?)\s*→\s*(.+)$', s)
        if m2: out.append((m2.group(1).strip(), m2.group(2).strip(), None)); continue
        if re.search(r'\(([^()]+)\)', s) and re.search(r'삭제|삭데', s):
            out.append((' '.join(re.findall(r'\(([^()]+)\)', s)), '', None)); continue
        if re.search(r'\(([^()]+)\)', s) and re.sub(r'\([^()]*\)', '', s).strip(' .~'):
            before = re.sub(r'\s+', ' ', re.sub(r'\([^()]*\)', '', s)).strip()
            after = re.sub(r'\s+', ' ', re.sub(r'\(([^()]*)\)', r'\1', s)).strip()
            out.append((before, after, None)); continue
        out.append(('', re.sub(r'[()]', '', s).strip(), None))
    return out


def load():
    rows = []
    for book in BOOKS:
        for f in sorted(glob.glob(f'{CD}/{book}/교정_비교/parts/chunk_*.json')):
            for p in json.load(open(f, encoding='utf-8')):
                for it in p['items']:
                    r = row(book, 'parts', p.get('no'), p.get('page'), p.get('chapter'),
                            it.get('before', ''), it.get('after', ''), it.get('q', ''), it.get('mark'))
                    if r:
                        r['파일'] = os.path.relpath(f, ROOT)
                        if '재판독(2026-12-06)' in (it.get('q') or ''): r['출처'] = 'parts·재판독1206'
                        rows.append(r)
    extra = [('종말론', f'{CD}/종말론/교정_비교/검수보드/요청_건.json', '2차 요청1206'),
             ('계시록', f'{CD}/계시록/교정_비교/검수보드/초록_건.json', '2차 초록1204')]
    for book, f, src in extra:
        if not os.path.exists(f): continue
        for x in json.load(open(f, encoding='utf-8')):
            photo = x.get('카톡원본') or (x.get('사진') or [''])[0] if isinstance(x.get('사진'), list) else x.get('카톡원본') or x.get('사진')
            if src.startswith('2차 초록'):          # 계시록 초록: 괄호는 본문 글자, 넣은 말은 '말' 칸
                m2 = re.search(r'(\S+)\s*→\s*(\S+)', x.get('지시', ''))
                segs = [(m2.group(1), m2.group(2), None)] if m2 else [('', w, None) for w in x.get('말', [])]
            else:
                segs = parse_directive(x.get('지시', ''))
            for b, a, forced in segs:
                r = row(book, src, photo, None, x.get('장'), b, a)
                if not r: continue
                if forced: r.update(종류=KIND_LABEL[forced], 방향=[], 덩어리=[])
                if '말씀 박스' in x.get('지시', '') or '박스' in x.get('지시', ''): r.update(종류=KIND_LABEL['내용보강'], 방향=[], 덩어리=[])
                if '원어' in x.get('지시', '') and not b: r.update(종류=KIND_LABEL['원어'], 방향=[], 덩어리=[])
                r['파일'] = os.path.relpath(f, ROOT); r['지시'] = x.get('지시', '')[:120]
                rows.append(r)
    return rows


SIT_ORDER = ['도입', '정의', '논증', '반론', '질문', '전환', '강조', '권면', '기타']
# 35번 칸: 세부 상황의 방향 분포가 뚜렷이 갈린 곳만 나눈다(2026-12-07 집계 기준).
def cell(sit, sub):
    if sit == '정의': return '정의 · 짧은 단정' if sub == '짧은 단정' else '정의 · 뜻풀이'
    if sit == '강조': return f'강조 · {sub}'
    if sit == '기타': return '기타 · 예화' if sub == '예화' else '기타 · 표·박스·제목'
    return sit
CELL_ORDER = ['도입', '정의 · 뜻풀이', '정의 · 짧은 단정', '논증', '반론', '질문', '전환', '강조 · 긍정 단정',
              '강조 · 부정 단정', '권면', '기타 · 예화', '기타 · 표·박스·제목']


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = load()
    with open(f'{OUT}/tone-by-situation_canon4.jsonl', 'w', encoding='utf-8') as w:
        for r in rows: w.write(json.dumps(r, ensure_ascii=False) + '\n')
    expr = [r for r in rows if r['종류'] == '표현' and r['방향']]
    kinds = collections.Counter((r['책'], r['종류']) for r in rows)
    L = ['# 말투 상황별 집계 (정본 4권 손교정)', '',
         '> 자동 생성: `python3 -I .claude/skills/textbook-dict/scripts/build_tone_data.py`. 손으로 고치지 않는다. 데이터: `dictionary/tone-by-situation_canon4.jsonl`.', '',
         '## 재료와 종류', '', '| 종류 | ' + ' | '.join(BOOKS) + ' | 합 |', '|---|' + '---|' * (len(BOOKS) + 1)]
    for k in sorted({k for _, k in kinds}, key=lambda k: -sum(kinds[(b, k)] for b in BOOKS)):
        L.append(f'| {k} | ' + ' | '.join(str(kinds[(b, k)]) for b in BOOKS) + f' | {sum(kinds[(b, k)] for b in BOOKS)} |')
    L.append('| 전체 | ' + ' | '.join(str(sum(1 for r in rows if r['책'] == b)) for b in BOOKS) + f' | {len(rows)} |')
    src = collections.Counter((r['책'], r['출처']) for r in rows)
    L += ['', '출처별: ' + ' · '.join(f'{b} {s} {n}' for (b, s), n in sorted(src.items())), '',
          f'표현 쌍(방향 1개 이상): ' + ' · '.join(f"{b} {sum(1 for r in expr if r['책'] == b)}" for b in BOOKS) + f' · 합 {len(expr)}', '']
    for sit in SIT_ORDER:
        rs = [r for r in expr if r['상황'] == sit]
        if not rs: continue
        L += [f'## {sit} ({len(rs)}줄)', '']
        subs = collections.Counter(r['세부'] for r in rs)
        L.append('세부: ' + ' · '.join(f'{s} {n}' for s, n in sorted(subs.items(), key=lambda x: (-x[1], x[0]))))
        L.append('')
        for sub in [None] + [s for s, _ in sorted(subs.items(), key=lambda x: (-x[1], x[0]))]:
            part = rs if sub is None else [r for r in rs if r['세부'] == sub]
            if sub is not None and len(subs) == 1: break
            c = collections.Counter((d, r['책']) for r in part for d in r['방향'])
            dirs = sorted({d for d, _ in c}, key=lambda d: (0 if sum(1 for b in BOOKS if c[(d, b)]) >= 2 else 1, -sum(c[(d, b)] for b in BOOKS), d))
            L += [f'### {sit} · {sub or "전체"} ({len(part)}줄)', '', '| 방향 | 마·종·구·계 | 합 | 30/40 |', '|---|---|---|---|']
            for d in dirs:
                tot = sum(c[(d, b)] for b in BOOKS); nb = sum(1 for b in BOOKS if c[(d, b)])
                keep = tot >= 3 and (nb >= 2 or tot >= 4)
                L.append(f"| {d}{'' if keep else ' ·'} | {'·'.join(str(c[(d, b)]) for b in BOOKS)} | {tot} | {REF.get(d, '-')} |")
            L.append('')
            if sub is None: continue
            for d in dirs[:3]:
                ex = [r for r in part if d in r['방향'] and len(r['before']) <= 90 and len(r['방향']) <= 2]
                ex.sort(key=lambda r: (len(r['before']) + len(r['after']), r['before']))
                seen = set()
                for r in ex:
                    if r['책'] in seen: continue
                    seen.add(r['책'])
                    L.append(f"- {d}: \"{r['before']}\" → \"{r['after']}\" ({r['책']} {r['쪽'] or ''}쪽, 사진 {r['사진']})")
                    if len(seen) >= 2: break
            L.append('')
    L += ['표에서 이름 뒤 ` ·`는 35번 기준(3건 이상, 한 권만이면 4건 이상) 아래라 35번에 안 올리는 줄이다.', '']
    # ---- 35번 칸별 표(기준 넘은 줄만) ----
    L += ['## 35번 칸별 표', '', '35_tone-dictionary.md 표는 이 절을 옮긴 것이다. 두 권 이상에서 나온 방향이 앞, 그 안은 건수순.', '']
    for cl in CELL_ORDER:
        part = [r for r in expr if r['칸'] == cl]
        if not part: continue
        c = collections.Counter((d, r['책']) for r in part for d in r['방향'])
        dirs = sorted({d for d, _ in c}, key=lambda d: (0 if sum(1 for b in BOOKS if c[(d, b)]) >= 2 else 1, -sum(c[(d, b)] for b in BOOKS), d))
        per = '·'.join(str(sum(1 for r in part if r['책'] == b)) for b in BOOKS)
        L += [f'### {cl} (표본 {len(part)}줄, 마·종·구·계 {per})', '', '| 방향 | 마·종·구·계 | 30/40 |', '|---|---|---|']
        for d in dirs:
            tot = sum(c[(d, b)] for b in BOOKS); nb = sum(1 for b in BOOKS if c[(d, b)])
            if tot >= 3 and (nb >= 2 or tot >= 4):
                L.append(f"| {d} | {'·'.join(str(c[(d, b)]) for b in BOOKS)} | {REF.get(d, '-')} |")
        L.append('')

    open(f'{OUT}/tone-by-situation_summary.md', 'w', encoding='utf-8').write('\n'.join(L))
    print(f'rows {len(rows)} · 표현 {len(expr)} → {OUT}')
    for b in BOOKS: print(' ', b, sum(1 for r in rows if r['책'] == b), '표현', sum(1 for r in expr if r['책'] == b))


if __name__ == '__main__':
    main()
