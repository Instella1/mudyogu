#!/usr/bin/env python3
"""초성 배틀 단어 사전 만들기 → web/games/chosung/words.js

재료 (인터넷에서 받아 둔 폴더·파일을 인자로):
  1) 국립국어원 한국어기초사전 XML (CC BY-SA 2.0 KR) — 쉬운 말 (컴퓨터·추천 단어·랜덤 초성에 씀)
     git clone --depth 1 https://github.com/spellcheck-ko/korean-dict-nikl-krdict.git krdict
  2) 국립국어원 표준국어대사전 XML (CC BY-SA 2.0 KR) — 판정용으로 넓히기 (람다·론도 같은 말)
     git clone --depth 1 https://github.com/spellcheck-ko/korean-dict-nikl-stdict.git stdict
  3) (순서 정하기용) 자막 단어 빈도  hermitdave/FrequencyWords content/2018/ko/ko_full.txt (MIT)

  python3 tools/build_chosung_dict.py krdict ko_full.txt stdict

- 두 사전의 '단어' 중 명사·대명사·수사, 2~3글자 한글만 (띄어 쓴 합성어·붙임표는 붙여서, 동음이의 번호 제거).
- 표준국어대사전은 뜻풀이 종류가 '일반어'인 것만 (방언·옛말·북한어 빼기), 사람·땅·책 이름(고유 명사)만 있는 말도 뺀다.
- words.js:
    CHOSUNG_WORDS  한국어기초사전 단어, 쉬운 순 (학습 등급 초급 → 중급 → 고급 → 없음, 같은 등급 안에선 자주 쓰는 순)
    CHOSUNG_EXTRA2 표준국어대사전에만 있는 2글자: 첫 글자가 같은 것끼리 '첫글자+둘째글자들' (예: 가아악안 = 가아 가악 가안)
    CHOSUNG_EXTRA3 표준국어대사전에만 있는 3글자: '첫글자+(둘째셋째)들'
"""
import glob
import re
import sys
from itertools import groupby
from pathlib import Path

POS = {'명사', '대명사', '수사'}
TIER = {'초급': 0, '중급': 1, '고급': 2}
PROPER = {'인명', '지명', '책명', '고유명 일반'}
OUT = Path(__file__).resolve().parent.parent / 'web/games/chosung/words.js'
OK = re.compile('[가-힣]{2,3}')


def read_krdict(d):
    words = {}   # 단어 → 등급 (0 초급 · 1 중급 · 2 고급 · 3 없음)
    for f in sorted(glob.glob(str(Path(d) / '*.xml'))):
        s = open(f, encoding='utf-8').read()
        for m in re.finditer(r'<LexicalEntry att="id" val="\d+">(.*?)</LexicalEntry>', s, re.S):
            b = m.group(1)
            unit = re.search(r'att="lexicalUnit" val="([^"]*)"', b)
            pos = re.search(r'att="partOfSpeech" val="([^"]*)"', b)
            w = re.search(r'att="writtenForm" val="([^"]*)"', b)
            if not (unit and pos and w) or unit.group(1) != '단어' or pos.group(1) not in POS:
                continue
            word = w.group(1).replace(' ', '')
            if OK.fullmatch(word):
                lv = re.search(r'att="vocabularyLevel" val="([^"]*)"', b)
                words[word] = min(words.get(word, 9), TIER.get(lv.group(1) if lv else '', 3))
    return words


def read_stdict(d):
    out = set()
    for f in sorted(glob.glob(str(Path(d) / '*.xml'))):
        s = open(f, encoding='utf-8').read()
        for it in re.finditer(r'<word_info>(.*?)</word_info>\s*</item>', s, re.S):
            b = it.group(1)
            if '<word_unit>단어</word_unit>' not in b:
                continue
            w = re.search(r'<word><!\[CDATA\[(.*?)\]\]></word>', b)
            word = re.sub(r'[-^ 0-9]', '', w.group(1)) if w else ''
            if not OK.fullmatch(word):
                continue
            for pi in re.finditer(r'<pos_info>(.*?)</pos_info>', b, re.S):
                pb = pi.group(1)
                pos = re.search(r'<pos>(.*?)</pos>', pb)
                if not pos or pos.group(1) not in POS:
                    continue
                for si in re.finditer(r'<sense_info>(.*?)</sense_info>', pb, re.S):
                    sb = si.group(1)
                    t = re.search(r'<type>(.*?)</type>', sb)
                    cats = set(re.findall(r'<cat>(.*?)</cat>', sb))
                    if t and t.group(1) == '일반어' and not (cats and cats <= PROPER):
                        out.add(word)
    return out


def pack(words, n):
    """첫 글자가 같은 단어끼리: 첫글자 + 나머지들 (n 글자 단어)"""
    ws = sorted(w for w in words if len(w) == n)
    return ' '.join(k + ''.join(w[1:] for w in g) for k, g in groupby(ws, key=lambda w: w[0]))


def main():
    words = read_krdict(sys.argv[1])
    freq = {}
    if len(sys.argv) > 2:
        for line in open(sys.argv[2], encoding='utf-8'):
            p = line.rstrip('\n').rsplit(' ', 1)
            if len(p) == 2 and p[0] in words:
                freq[p[0]] = int(p[1])
    extra = (read_stdict(sys.argv[3]) - set(words)) if len(sys.argv) > 3 else set()
    ordered = sorted(words, key=lambda w: (words[w], -freq.get(w, 0), w))
    OUT.write_text(
        '/* 초성 배틀 단어 사전 — tools/build_chosung_dict.py 로 만듦. 직접 고치지 말 것.\n'
        ' * 출처: 국립국어원 한국어기초사전 · 표준국어대사전 (CC BY-SA 2.0 KR) 명사·대명사·수사 2~3글자.\n'
        ' * CHOSUNG_WORDS: 한국어기초사전, 학습 등급(초급→중급→고급→없음) 다음 자주 쓰는 순\n'
        ' *   (자막 단어 빈도, hermitdave/FrequencyWords, MIT).\n'
        ' * CHOSUNG_EXTRA2/3: 표준국어대사전에만 있는 말, 첫 글자별로 묶음 (가아악안 = 가아 가악 가안). */\n'
        'window.CHOSUNG_WORDS = "' + ' '.join(ordered) + '";\n'
        'window.CHOSUNG_EXTRA2 = "' + pack(extra, 2) + '";\n'
        'window.CHOSUNG_EXTRA3 = "' + pack(extra, 3) + '";\n',
        encoding='utf-8')
    print(f'쉬운 말 {len(ordered)} + 표준국어대사전 {len(extra)} = {len(ordered) + len(extra)} 단어 → {OUT} ({OUT.stat().st_size // 1024} KB)')


if __name__ == '__main__':
    main()
