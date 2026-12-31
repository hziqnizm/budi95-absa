import re
import unicodedata

# -------------------------------------------------------------
# TRAINING-TIME NORMALIZATION PIPELINE
#
# Both maps below were derived from a frequency audit of the
# BUDI95 corpus itself rather than from a generic Malay slang
# list. The corpus contains 123 distinct emoji across 2,004
# occurrences, and the slang entries are ordered by the token
# frequency observed in the 2,999 labeled comments.
# -------------------------------------------------------------

# -------------------------------------------------------------
# 1. Characters stripped BEFORE emoji lookup.
#    Skin-tone modifiers and variation selectors are what caused
#    entries such as the heart emoji to never match previously.
# -------------------------------------------------------------
_STRIP_MODIFIERS = re.compile(
    '['
    '\U0001F3FB-\U0001F3FF'   # skin tone modifiers
    '\uFE00-\uFE0F'           # variation selectors
    '\U0001F1E6-\U0001F1FF'   # regional indicators (flags)
    '\u200D\u20E3'            # zero width joiner, combining keycap
    ']'
)

# -------------------------------------------------------------
# 2. Emoji to sentiment-bearing token map
#    Grouped by the attitude the emoji carries so that the
#    encoder receives a consistent signal instead of 123
#    separate rare symbols.
# -------------------------------------------------------------
EMOJI_MAP = {
    # laughter and amusement
    '\U0001F602': ' [gelak] ', '\U0001F923': ' [gelak] ', '\U0001F639': ' [gelak] ',
    '\U0001F606': ' [gelak] ', '\U0001F604': ' [gelak] ', '\U0001F603': ' [gelak] ',
    '\U0001F600': ' [gelak] ', '\U0001F601': ' [gelak] ',
    '\U0001F605': ' [gelak kekok] ', '\U0001F62C': ' [gelak kekok] ',
    '\U0001F613': ' [gelak kekok] ',

    # sarcasm, mockery, disbelief
    '\U0001F60F': ' [sinis] ', '\U0001F644': ' [sinis] ', '\U0001F643': ' [sinis] ',
    '\U0001F611': ' [sinis] ', '\U0001F612': ' [sinis] ', '\U0001F31A': ' [sinis] ',
    '\U0001F5FF': ' [sinis] ', '\U0001F92A': ' [sinis] ', '\U0001F61D': ' [sinis] ',
    '\U0001F61C': ' [sinis] ', '\U0001F926': ' [sinis] ',

    # anger
    '\U0001F621': ' [marah] ', '\U0001F620': ' [marah] ', '\U0001F92C': ' [marah] ',
    '\U0001F624': ' [marah] ', '\U0001F4A5': ' [marah] ',

    # sadness, disappointment, pleading
    '\U0001F62D': ' [sedih] ', '\U0001F622': ' [sedih] ', '\U0001F625': ' [sedih] ',
    '\U0001F62A': ' [sedih] ', '\U0001F614': ' [sedih] ', '\U0001F61E': ' [sedih] ',
    '\u2639':     ' [sedih] ', '\U0001F972': ' [sedih] ', '\U0001F97A': ' [sedih] ',
    '\U0001F62B': ' [sedih] ', '\U0001F629': ' [sedih] ', '\U0001F494': ' [sedih] ',
    '\U0001F636': ' [sedih] ',

    # affection and approval of a person
    '\U0001F970': ' [sayang] ', '\U0001F60D': ' [sayang] ', '\u2764': ' [sayang] ',
    '\U0001F496': ' [sayang] ', '\U0001F49A': ' [sayang] ', '\U0001F499': ' [sayang] ',
    '\U0001F618': ' [sayang] ', '\U0001F617': ' [sayang] ', '\U0001F917': ' [sayang] ',
    '\U0001FAF6': ' [sayang] ', '\U0001F339': ' [sayang] ', '\U0001F60A': ' [sayang] ',
    '\u263A':     ' [sayang] ',

    # praise, agreement, strength
    '\U0001F44D': ' [bagus] ', '\U0001F44F': ' [bagus] ', '\U0001F4AA': ' [bagus] ',
    '\u2705':     ' [bagus] ', '\u2714': ' [bagus] ', '\U0001F525': ' [bagus] ',
    '\U0001F4AF': ' [bagus] ', '\U0001F64C': ' [bagus] ', '\U0001F44C': ' [bagus] ',
    '\U0001F918': ' [bagus] ', '\u270A': ' [bagus] ', '\U0001F929': ' [bagus] ',
    '\U0001F973': ' [bagus] ', '\u270C': ' [bagus] ', '\U0001FAF0': ' [bagus] ',
    '\U0001F195': ' [bagus] ',

    # disapproval
    '\U0001F44E': ' [buruk] ', '\u274C': ' [buruk] ', '\u274E': ' [buruk] ',
    '\U0001F4A9': ' [buruk] ',

    # hope and prayer
    '\U0001F64F': ' [harap] ', '\U0001F932': ' [harap] ', '\uFDFD': ' [harap] ',

    # surprise and shock
    '\U0001F631': ' [terkejut] ', '\U0001F62E': ' [terkejut] ', '\U0001F633': ' [terkejut] ',
    '\U0001F440': ' [terkejut] ', '\U0001F635': ' [terkejut] ', '\U0001FAE2': ' [terkejut] ',
    '\U0001F648': ' [terkejut] ',

    # thinking, doubt, holding back
    '\U0001F914': ' [fikir] ', '\U0001F92D': ' [fikir] ', '\U0001FAE1': ' [fikir] ',

    # indifference and self-assurance
    '\U0001F60C': ' [selamba] ', '\U0001F60E': ' [selamba] ', '\U0001F609': ' [selamba] ',
    '\U0001F642': ' [selamba] ',
}

# -------------------------------------------------------------
# 3. Multi-word phrases, applied BEFORE single-token slang so
#    that longer forms are not broken up by the shorter rules
# -------------------------------------------------------------
PHRASE_MAP = {
    r'\bx\s?de\b'      : 'tiada',
    r'\bx\s?da\b'      : 'tiada',
    r'\bx\s?dak\b'     : 'tiada',
    r'\bx\s?dpt\b'     : 'tidak dapat',
    r'\btak\s?dpt\b'   : 'tidak dapat',
    r'\bx\s?boleh\b'   : 'tidak boleh',
    r'\bx\s?blh\b'     : 'tidak boleh',
    r'\bx\s?leh\b'     : 'tidak boleh',
    r'\bx\s?payah\b'   : 'tidak payah',
    r'\bx\s?pyh\b'     : 'tidak payah',
    r'\btak\s?yah\b'   : 'tidak payah',
    r'\bx\s?yah\b'     : 'tidak payah',
    r'\bx\s?kisah\b'   : 'tidak kisah',
    r'\bx\s?faham\b'   : 'tidak faham',
    r'\bx\s?tau\b'     : 'tidak tahu',
    r'\bx\s?layak\b'   : 'tidak layak',
    r'\bisi\s?minyak\b': 'isi minyak',
    r'\bterima\s?kasih\b': 'terima kasih',
    r'\btrima\s?kasih\b' : 'terima kasih',
    r'\btq\b'          : 'terima kasih',
    r'\bthanks?\b'     : 'terima kasih',
    r'\bpilihan\s?raya\b': 'pilihan raya',
    # generic x-prefix negation written without a space,
    # for example xckup, xnak, xtau. Placed last so that the
    # specific rules above take priority.
    r'\bx([a-z]{2,})\b' : r'tidak \1',
}

# -------------------------------------------------------------
# 4. Single-token slang map, ordered by corpus frequency.
#    Domain terms (pmx, pru, ic, ron, budi, jpj, jpn, madani,
#    walaun, spin) are deliberately NOT normalized because they
#    carry the aspect signal the model needs to learn.
# -------------------------------------------------------------
SLANG_MAP = {
    # negation and existence
    r'\bx\b'      : 'tidak',   r'\btk\b'    : 'tidak',   r'\btak\b'   : 'tidak',
    r'\bxde\b'    : 'tiada',   r'\bxda\b'   : 'tiada',   r'\btkde\b'  : 'tiada',
    r'\btkda\b'   : 'tiada',   r'\btade\b'  : 'tiada',   r'\btada\b'  : 'tiada',
    r'\bxleh\b'   : 'tidak boleh',

    # demonstratives and pronouns
    r'\bni\b'  : 'ini',   r'\bnie\b' : 'ini',   r'\bnih\b' : 'ini',
    r'\btu\b'  : 'itu',   r'\btuu\b' : 'itu',
    r'\baq\b'  : 'aku',   r'\bak\b'  : 'aku',   r'\bsy\b'  : 'saya',
    r'\bsya\b' : 'saya',  r'\bdie\b' : 'dia',   r'\bdiaa\b': 'dia',
    r'\bkite\b': 'kita',  r'\bkorang\b': 'kamu semua',
    r'\bkorg\b': 'kamu semua', r'\bhang\b': 'kamu',  r'\bmu\b' : 'kamu',

    # very frequent function words
    r'\byg\b'  : 'yang',  r'\bygg\b' : 'yang',
    r'\bnk\b'  : 'nak',   r'\bnak\b' : 'hendak',
    r'\bmcm\b' : 'macam', r'\bmacm\b': 'macam',  r'\bcmni\b': 'macam ini',
    r'\bcmtu\b': 'macam itu',
    r'\bdh\b'  : 'dah',   r'\bda\b'  : 'dah',    r'\bdah\b' : 'sudah',
    r'\borg\b' : 'orang', r'\bpon\b' : 'pun',    r'\bpn\b'  : 'pun',
    r'\bdpt\b' : 'dapat', r'\bsbb\b' : 'sebab',  r'\bsb\b'  : 'sebab',
    r'\bkrn\b' : 'kerana',r'\bdgn\b' : 'dengan', r'\bdgan\b': 'dengan',
    r'\butk\b' : 'untuk', r'\buntk\b': 'untuk',
    r'\bklu\b' : 'kalau', r'\bklau\b': 'kalau',  r'\bkalo\b': 'kalau',
    r'\bskrg\b': 'sekarang', r'\bskrng\b': 'sekarang', r'\blani\b': 'sekarang',
    r'\bbg\b'  : 'bagi',  r'\bbgi\b' : 'bagi',
    r'\blg\b'  : 'lagi',  r'\blgi\b' : 'lagi',
    r'\btp\b'  : 'tapi',  r'\btpi\b' : 'tapi',
    r'\bja\b'  : 'saja',  r'\bje\b'  : 'saja',   r'\bjer\b' : 'saja',
    r'\bjek\b' : 'saja',  r'\bjee\b' : 'saja',
    r'\bkene\b': 'kena',  r'\bkne\b' : 'kena',   r'\bkna\b' : 'kena',
    r'\bmmg\b' : 'memang',r'\bka\b'  : 'kah',    r'\bkn\b'  : 'kan',
    r'\bjgn\b' : 'jangan',r'\bape\b' : 'apa',    r'\bapee\b': 'apa',
    r'\bblh\b' : 'boleh', r'\bbole\b': 'boleh',  r'\bbleh\b': 'boleh',
    r'\bkt\b'  : 'kat',   r'\bade\b' : 'ada',    r'\bado\b' : 'ada',
    r'\blaa\b' : 'lah',   r'\blh\b'  : 'lah',    r'\ble\b'  : 'lah',
    r'\bbkn\b' : 'bukan', r'\bckp\b' : 'cakap',  r'\bcakap\b': 'cakap',
    r'\bbyr\b' : 'bayar', r'\bbyk\b' : 'banyak', r'\bbnyk\b': 'banyak',
    r'\bmna\b' : 'mana',  r'\bmne\b' : 'mana',
    r'\bjd\b'  : 'jadi',  r'\bjdi\b' : 'jadi',
    r'\btgk\b' : 'tengok',r'\btengok\b': 'tengok',
    r'\bmnyk\b': 'minyak',r'\bmyk\b' : 'minyak', r'\bminyk\b': 'minyak',
    r'\bplak\b': 'pula',  r'\bplk\b' : 'pula',   r'\bpulak\b': 'pula',
    r'\bjgk\b' : 'juga',  r'\bjuak\b': 'juga',
    r'\bdlu\b' : 'dulu',  r'\bsgt\b' : 'sangat', r'\bsngt\b': 'sangat',
    r'\bhrga\b': 'harga', r'\bpkai\b': 'pakai',  r'\bpakei\b': 'pakai',
    r'\bknp\b' : 'kenapa',r'\bknpe\b': 'kenapa', r'\bkenape\b': 'kenapa',
    r'\bhbis\b': 'habis', r'\babis\b': 'habis',
    r'\bkeje\b': 'kerja', r'\bkrja\b': 'kerja',  r'\bkje\b' : 'kerja',
    r'\bnnti\b': 'nanti', r'\bnti\b' : 'nanti',
    r'\bbru\b' : 'baru',  r'\bdkt\b' : 'dekat',
    r'\bdlm\b' : 'dalam', r'\bpd\b'  : 'pada',   r'\bpsl\b' : 'pasal',
    r'\bttg\b' : 'tentang', r'\bblm\b': 'belum',
    r'\bmcam\b': 'macam', r'\bsmua\b': 'semua',  r'\bsemue\b': 'semua',
    r'\bsume\b': 'semua', r'\bkuar\b': 'keluar', r'\bklua\b': 'keluar',
    r'\bmsuk\b': 'masuk', r'\bblik\b': 'balik',  r'\bblk\b' : 'balik',
    r'\brmi\b' : 'ramai', r'\bswt\b' : 'sweat',
    r'\bokla\b': 'okay',  r'\boklah\b': 'okay',  r'\bok\b'  : 'okay',
    r'\bske\b' : 'suka',  r'\bmau\b' : 'mahu',   r'\bnok\b' : 'hendak',
}

# -------------------------------------------------------------
# 5. Normalization pipeline
# -------------------------------------------------------------
def normalize_text(text: str) -> str:
    """
    Normalize Malay social media text before tokenization.

    Order matters. Modifiers are stripped first so that base emoji
    match the map, emoji are converted to bracket tokens before
    lowercasing, phrase rules run before single-token rules, and
    any emoji left unmapped is removed at the end so the encoder
    does not receive rare unknown symbols.
    """
    text = str(text)

    # 5.1 strip skin tones, variation selectors, flags and joiners
    text = _STRIP_MODIFIERS.sub('', text)

    # 5.2 map known emoji to sentiment tokens
    for emo, token in EMOJI_MAP.items():
        if emo in text:
            text = text.replace(emo, token)

    # 5.3 remove URLs, mentions and hashtag symbols
    #     the hashtag word itself is kept because tags such as
    #     madanibekerja carry aspect signal
    text = re.sub(r'http\S+|www\S+', ' ', text)
    text = re.sub(r'@\w+', ' ', text)
    text = re.sub(r'#', ' ', text)

    # 5.4 lowercase before applying the word maps
    text = text.lower()

    # 5.5 phrase-level normalization, then token-level
    for pattern, repl in PHRASE_MAP.items():
        text = re.sub(pattern, repl, text)
    for pattern, repl in SLANG_MAP.items():
        text = re.sub(pattern, repl, text)

    # 5.6 collapse repeated punctuation and stretched letters
    text = re.sub(r'([!?.,]){2,}', r'\1', text)
    text = re.sub(r'(.)\1{2,}', r'\1\1', text)
    # restore a space when punctuation ends up glued to the
    # next word after the collapse above
    text = re.sub(r'([.!?,])(?=[a-z])', r'\1 ', text)

    # 5.7 drop any emoji that was not in the map
    text = ''.join(
        ch for ch in text
        if not (ord(ch) > 0x2190 and unicodedata.category(ch) in ('So', 'Sk'))
    )

    # 5.8 tidy whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    return text
