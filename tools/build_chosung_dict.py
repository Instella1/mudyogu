#!/usr/bin/env python3
"""초성 배틀 단어 사전 만들기 → web/games/chosung/words.js

재료 (인터넷에서 받아 둔 폴더를 인자로):
  1) 국립국어원 한국어기초사전 XML (CC BY-SA 2.0 KR)
     git clone --depth 1 https://github.com/spellcheck-ko/korean-dict-nikl-krdict.git krdict
  2) (순서 정하기용, 선택) 자막 단어 빈도  hermitdave/FrequencyWords content/2018/ko/ko_full.txt (MIT)

  python3 tools/build_chosung_dict.py krdict ko_full.txt

- 한국어기초사전의 '단어' 중 명사·대명사·수사만, 2~3글자 한글만 (띄어 쓴 합성어는 붙여서).
  표준국어대사전처럼 아무도 모르는 한자어가 잔뜩 들어 있지 않아서 '아무거나 찍기'가 잘 안 된다.
- 쉬운 순서로 정렬해서 (사전의 학습 등급 초급 → 중급 → 고급 → 등급 없음, 같은 등급 안에선 자주 쓰는 순) 넣는다 → 게임이 앞쪽 단어로 '좋은 초성'을 고르고, 컴퓨터 난이도·놓친 단어 예시에 쓴다.
"""
import glob
import re
import sys
from pathlib import Path

POS = {'명사', '대명사', '수사'}
TIER = {'초급': 0, '중급': 1, '고급': 2}
OUT = Path(__file__).resolve().parent.parent / 'web/games/chosung/words.js'


def main():
    kr_dir = Path(sys.argv[1])
    freq_file = sys.argv[2] if len(sys.argv) > 2 else None
    words = {}   # 단어 → 등급 (0 초급 · 1 중급 · 2 고급 · 3 없음)
    for f in sorted(glob.glob(str(kr_dir / '*.xml'))):
        s = open(f, encoding='utf-8').read()
        for m in re.finditer(r'<LexicalEntry att="id" val="\d+">(.*?)</LexicalEntry>', s, re.S):
            b = m.group(1)
            unit = re.search(r'att="lexicalUnit" val="([^"]*)"', b)
            pos = re.search(r'att="partOfSpeech" val="([^"]*)"', b)
            w = re.search(r'att="writtenForm" val="([^"]*)"', b)
            if not (unit and pos and w) or unit.group(1) != '단어' or pos.group(1) not in POS:
                continue
            word = w.group(1).replace(' ', '')
            if re.fullmatch('[가-힣]{2,3}', word):
                lv = re.search(r'att="vocabularyLevel" val="([^"]*)"', b)
                t = TIER.get(lv.group(1) if lv else '', 3)
                words[word] = min(words.get(word, 9), t)
    freq = {}
    if freq_file:
        for line in open(freq_file, encoding='utf-8'):
            p = line.rstrip('\n').rsplit(' ', 1)
            if len(p) == 2 and p[0] in words:
                freq[p[0]] = int(p[1])
    ordered = sorted(words, key=lambda w: (words[w], -freq.get(w, 0), w))
    OUT.write_text(
        '/* 초성 배틀 단어 사전 — tools/build_chosung_dict.py 로 만듦. 직접 고치지 말 것.\n'
        ' * 출처: 국립국어원 한국어기초사전 (CC BY-SA 2.0 KR) 명사·대명사·수사 2~3글자.\n'
        ' * 순서: 학습 등급(초급→중급→고급→없음) 다음 자주 쓰는 순 (자막 단어 빈도, hermitdave/FrequencyWords, MIT). */\n'
        'window.CHOSUNG_WORDS = "' + ' '.join(ordered) + '";\n',
        encoding='utf-8')
    print(f'{len(ordered)} 단어 → {OUT} ({OUT.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
