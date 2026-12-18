# 표지 글꼴 받기

표지 템플릿(`head.html`)은 아래 글꼴 파일을 `assets/fonts/`에서 찾습니다. 글꼴은 각 제작사 라이선스라 엔진에 넣지 않았습니다. 없으면 시스템 글꼴로 찍힙니다.

설치할 때 AI가 눈누(noonnu.cc)에서 이름으로 찾아 받습니다.

```bash
python3 .claude/skills/textbook-cover/scripts/noonnu.py search "<글꼴 이름>"
python3 .claude/skills/textbook-cover/scripts/noonnu.py get <id> --dest .claude/skills/textbook-spread/assets/fonts/
```

받은 파일 이름이 아래와 다르면 아래 이름으로 바꿔 둡니다.

- MaruBuri-Light.woff2
- MaruBuri-Regular.woff2
- MaruBuri-SemiBold.woff2
- Eulyoo1945-Regular.woff
- Eulyoo1945-SemiBold.woff
- Hahmlet-Light.woff2
- Hahmlet-Bold.woff2
- S-CoreDream-1Thin.woff
- S-CoreDream-2ExtraLight.woff
- S-CoreDream-6Bold.woff
- GraceSerif-Regular.woff2
- GraceSerif-Bold.woff2
- Paperlogy-9Black.woff2
- Paperlogy-2ExtraLight.woff2
- KimjungchulMyungjo-Regular.woff2
- KimjungchulMyungjo-Bold.woff2
- KMU80SungkokSerif.woff2
- Chosunilbo_myungjo.woff
- NotoSansKR-VF.ttf
