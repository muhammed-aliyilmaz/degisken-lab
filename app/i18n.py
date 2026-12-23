"""TR / EN texts. Question text is built here from language-neutral question dicts."""
from bank import ITEM_BY_ID
from topics import TAG_NAME, TOPIC_NAME, WEEKS

LANGS = {"tr": "Türkçe", "en": "English"}

TYPE_NAME = {
    "tr": {"nom": "Nominal", "ord": "Ordinal", "dis": "Kesikli", "con": "Sürekli"},
    "en": {"nom": "Nominal", "ord": "Ordinal", "dis": "Discrete", "con": "Continuous"},
}
TYPE_SHAPE = {"nom": "▲", "ord": "◆", "dis": "●", "con": "■"}

MODE_NAME = {
    "tr": {"box": "Kutuya At", "detective": "Veri Dedektifi", "trap": "Tuzak Soru",
           "tf": "Doğru / Yanlış", "ladder": "Ölçek Merdiveni",
           "mc": "Hızlı Soru", "case": "Vaka Dosyası"},
    "en": {"box": "Sort It", "detective": "Data Detective", "trap": "Trick Question",
           "tf": "True / False", "ladder": "Scale Ladder",
           "mc": "Quick Pick", "case": "Case File"},
}

RULE = {
    "tr": {
        "nom": "Kategoriler arasında doğal bir sıra yoktur; değişken yalnızca grupları adlandırır.",
        "ord": "Kategoriler doğal bir sıra taşır, ama kategoriler arasındaki aralıkların eşit olduğu varsayılamaz.",
        "dis": "Genellikle sayılarak elde edilir; ayrık değerler alır (0, 1, 2, …) ve iki değer arasındaki ara değerler anlamsızdır.",
        "con": "Ölçülerek elde edilir; kuramsal olarak bir aralıktaki her değeri alabilir. Kaç basamak yazıldığını ölçüm aletinin duyarlılığı belirler.",
    },
    "en": {
        "nom": "The categories have no natural order; the variable only names groups.",
        "ord": "The categories have a natural order, but we cannot assume that the gaps between them are equal.",
        "dis": "It is usually counted; it takes distinct values (0, 1, 2, …), and values in between make no sense.",
        "con": "It is measured; in theory it can take any value within a range. The precision of the instrument sets how many digits we record.",
    },
}

TRAP_NOTE = {
    "tr": {
        "nom": "Tuzak: buradaki sayılar yalnızca kod. 2, 1'den \"büyük\" değildir; bu kodların ortalaması anlamsızdır.",
        "ord": "Tuzak: kodlar sırayı gösterir, ama 1→2 farkı 2→3 farkına eşit değildir. Sayıyla kodlanması onu kesikli yapmaz.",
        "dis": "Tuzak: ortalama ondalıklı çıkabilir, ama her gözlem bir sayımdır.",
        "con": "Tuzak: değerlerin tam sayıya yuvarlanması onu kesikli yapmaz; ölçülen büyüklük süreklidir.",
    },
    "en": {
        "nom": "Trap: these numbers are only codes. 2 is not \"more\" than 1, and the mean of these codes means nothing.",
        "ord": "Trap: the codes show order, but the step 1→2 is not equal to 2→3. Number codes do not make it discrete.",
        "dis": "Trap: the mean can have decimals, but each observation is still a count.",
        "con": "Trap: rounding to whole numbers does not make it discrete; the measured quantity is continuous.",
    },
}

T = {
    "tr": {
        "app": "Değişken Lab",
        "tagline": "Biyoistatistik üzerine canlı sınıf yarışması",
        "host_card": "Oyunu yönet", "host_desc": "Projeksiyon ekranı. Oda açar, soruları yönetir.",
        "join_card": "Oyuna katıl", "join_desc": "Telefonundan PIN ve takma adla katıl.",
        "solo_card": "Tek başına alıştırma", "solo_desc": "12 soru, kendi hızında.",
        "go": "Başla", "back": "← Ana sayfa",
        "pin": "Oyun PIN'i", "nick": "Takma ad", "join": "Katıl",
        "err_pin": "Bu PIN ile açık bir oyun yok.", "err_nick": "Bu ad alınmış, başka bir ad seç.",
        "err_empty": "Takma ad yaz.", "err_started": "Oyun bitti; yeni oyunu bekle.",
        "host_pw": "Yönetici şifresi", "wrong_pw": "Şifre yanlış.",
        "new_room": "Yeni oda aç", "join_at": "Katılım adresi", "players": "oyuncu",
        "start": "Oyunu başlat ▶", "end_q": "Süreyi bitir", "show_board": "Sıralama ▶",
        "next_q": "Sonraki soru ▶", "podium": "Kürsü ▶", "new_game": "Yeni oyun",
        "waiting_players": "Oyuncular bekleniyor…", "q_of": "Soru {i} / {n}",
        "answered": "cevap", "time_up": "Süre doldu",
        "you_in": "Hazırsın!", "see_screen": "Adın ekranda. Öğretmen başlatınca soru burada çıkacak.",
        "sent": "Cevabın alındı", "wait_others": "Diğerleri bekleniyor…",
        "correct": "Doğru!", "wrong": "Yanlış", "no_answer": "Süre doldu, cevap yok",
        "points": "puan", "streak": "seri", "rank": "Sıran", "score": "Puan",
        "why": "Neden?", "answer_is": "Doğru cevap",
        "board": "Sıralama", "final": "Kürsü", "report": "Karnen",
        "per_type": "Türlere göre doğru sayın", "per_topic": "Konulara göre doğru sayın", "confused": "En çok karıştırdığın: {a} yerine {b} seçtin ({n} kez).",
        "review": "Tekrar bakmaya değer: {g} ({c}/{n}).",
        "pick_topic": "Konu seç", "pick_lead": "Yalnızca seçtiğin konudan soru gelir. Karışık oyunda her haftadan soru vardır.",
        "week": "{n}. hafta", "committee": "Komite {n}", "other_topic": "Başka konu", "short_game": "Klasik oyun",
        "all_right": "Hepsi doğru, harika iş!",
        "stmt_true": "İfade doğru.", "stmt_false": "İfade yanlış.",
        "ask_mc": "Doğru seçenek hangisi?", "ask_case": "Oku ve karar ver.",
        "no_confusion": "Belirgin bir karışıklık yok. Harika!",
        "best_streak": "En uzun seri", "total_correct": "Doğru",
        "class_summary": "Sınıf özeti", "hardest": "En zor soru",
        "next": "Sonraki ▶", "finish": "Sonucu gör ▶", "play_again": "Tekrar oyna",
        "ask_box": "Bu değişken hangi türdür?",
        "ask_detective": "Bu sütundaki veri hangi türdür?",
        "ask_trap": "Bu sütundaki veri hangi türdür?",
        "ask_tf": "Doğru mu, yanlış mı?",
        "ask_ladder": "Kategorileri doğal sırasına koy (yön fark etmez).",
        "stamp_trap": "TUZAK?", "examples": "Örnek değerler",
        "coding": "Kodlama", "mean": "Ortalama",
        "tf_stmt": "“{name}” {type} bir değişkendir.",
        "true": "Doğru", "false": "Yanlış",
        "tf_true": "İfade doğru: “{name}” gerçekten {type}.", "tf_false": "İfade yanlış: “{name}” {type} değil, {real}.",
        "ladder_ok": "Doğru sıra: {order}.",
        "ladder_rule": "Değerler sayı değil, doğal bir sırası olan kategoriler; bu yüzden değişken ordinaldir.",
        "ladder_gap": "Sıra var, ama adımların eşit olduğu varsayılamaz: “{a}” ile “{b}” arasındaki fark, “{c}” ile “{d}” arasındaki farkla aynı olmak zorunda değil.",
        "lang": "Dil", "sound": "Ses",
        "lobby_hint": "Telefonla QR kodu okut ya da adrese gir, PIN'i yaz.",
        "get_ready": "Hazır ol!", "go_on": "Devam", "pick_avatar": "Avatarını seç", "podium_me": "Kürsüdesin!", "well_played": "İyi oyundu!",
        "cheer_ok_0": "Harika!", "cheer_ok_1": "Tam isabet!", "cheer_ok_2": "Süpersin!", "cheer_ok_3": "Bravo, devam!",
        "cheer_no_0": "Pes etmek yok!", "cheer_no_1": "Bir sonrakinde!", "cheer_no_2": "Az kaldı!", "cheer_no_3": "Toparlanırsın!", "statement": "İfade", "trap_badge": "TUZAK!", "in_a_row": "üst üste doğru", "double": "Çift puan!", "passed": "{n} kişiyi geçtin!", "breakdown": "Temel {b} · Hız +{s} · Seri +{k}", "tied": "{name} ile berabersin.", "your_answer": "Senin cevabın", "class_right": "Doğru bilen: %{p}", "rank_n": "{n}. sıradasın", "lead": "Zirvedesin!",
        "behind": "Önündeki oyuncu: {name}, {d} puan fazlası var.",
        "auto": "Otomatik ilerle", "sound": "Ses",
        "home_title": "Biyoistatistiği oyunla öğren",
        "home_lead": "PIN'i ve takma adını yaz, oyuna katıl.",
        "teacher": "Oyunu yönet (öğretmen)", "practise": "Tek başına alıştır",
        "practise_set": "Herkese aynı sorular", "set_n": "Soru seti {n}",
        "joje_hi": "Ben Joje. Her sorudan sonra nedenini birlikte göreceğiz.",
        "this_round": "bu tur", "answer_on_phone": "Telefonundan cevapla",
        "lobby_wait": "Öğretmen oyunu başlatınca soru telefonunda çıkacak.",
    },
    "en": {
        "app": "Variable Lab",
        "tagline": "A live classroom quiz on biostatistics",
        "host_card": "Host a game", "host_desc": "Projector screen. Opens a room and runs the questions.",
        "join_card": "Join a game", "join_desc": "Join from your phone with the PIN and a nickname.",
        "solo_card": "Practise alone", "solo_desc": "12 questions at your own pace.",
        "go": "Start", "back": "← Home",
        "pin": "Game PIN", "nick": "Nickname", "join": "Join",
        "err_pin": "No open game with this PIN.", "err_nick": "This name is taken. Choose another one.",
        "err_empty": "Enter a nickname.", "err_started": "The game is over; wait for a new game.",
        "host_pw": "Host password", "wrong_pw": "Wrong password.",
        "new_room": "Open a new room", "join_at": "Join at", "players": "players",
        "start": "Start game ▶", "end_q": "End time", "show_board": "Leaderboard ▶",
        "next_q": "Next question ▶", "podium": "Podium ▶", "new_game": "New game",
        "waiting_players": "Waiting for players…", "q_of": "Question {i} / {n}",
        "answered": "answers", "time_up": "Time is up",
        "you_in": "You're in!", "see_screen": "Your name is on the screen. The question will appear here.",
        "sent": "Answer received", "wait_others": "Waiting for the others…",
        "correct": "Correct!", "wrong": "Wrong", "no_answer": "Time is up, no answer",
        "points": "points", "streak": "streak", "rank": "Your rank", "score": "Score",
        "why": "Why?", "answer_is": "Correct answer",
        "board": "Leaderboard", "final": "Podium", "report": "Your report card",
        "per_type": "Correct answers by type", "per_topic": "Correct answers by topic", "confused": "You confused most: chose {b} instead of {a} ({n} times).",
        "review": "Worth another look: {g} ({c}/{n}).",
        "pick_topic": "Choose a topic", "pick_lead": "Questions come only from the topic you choose. The mixed game has questions from every week.",
        "week": "Week {n}", "committee": "Committee {n}", "other_topic": "Other topic", "short_game": "Classic game",
        "all_right": "Everything correct. Great work!",
        "stmt_true": "The statement is true.", "stmt_false": "The statement is false.",
        "ask_mc": "Which option is correct?", "ask_case": "Read and decide.",
        "no_confusion": "No clear confusion. Great work!",
        "best_streak": "Best streak", "total_correct": "Correct",
        "class_summary": "Class summary", "hardest": "Hardest question",
        "next": "Next ▶", "finish": "See results ▶", "play_again": "Play again",
        "ask_box": "What type of variable is this?",
        "ask_detective": "What type of data is in this column?",
        "ask_trap": "What type of data is in this column?",
        "ask_tf": "True or false?",
        "ask_ladder": "Put the categories in their natural order (either direction).",
        "stamp_trap": "TRAP?", "examples": "Example values",
        "coding": "Coding", "mean": "Mean",
        "tf_stmt": "“{name}” is {art} {type} variable.",
        "true": "True", "false": "False",
        "tf_true": "The statement is true: “{name}” is indeed {type}.", "tf_false": "The statement is false: “{name}” is not {type}, it is {real}.",
        "ladder_ok": "Correct order: {order}.",
        "ladder_rule": "The values are not numbers but categories with a natural order, so the variable is ordinal.",
        "ladder_gap": "There is an order, but we cannot assume equal steps: the gap between “{a}” and “{b}” need not equal the gap between “{c}” and “{d}”.",
        "lang": "Language", "sound": "Sound",
        "lobby_hint": "Scan the QR code or open the address, then enter the PIN.",
        "get_ready": "Get ready!", "go_on": "Continue", "pick_avatar": "Pick your avatar", "podium_me": "You made the podium!", "well_played": "Well played!",
        "cheer_ok_0": "Awesome!", "cheer_ok_1": "Spot on!", "cheer_ok_2": "You rock!", "cheer_ok_3": "Keep it up!",
        "cheer_no_0": "Don't give up!", "cheer_no_1": "Next one is yours!", "cheer_no_2": "So close!", "cheer_no_3": "You'll bounce back!", "statement": "Statement", "trap_badge": "TRAP!", "in_a_row": "in a row", "double": "Double points!", "passed": "You passed {n}!", "breakdown": "Base {b} · Speed +{s} · Streak +{k}", "tied": "You are tied with {name}.", "your_answer": "Your answer", "class_right": "{p}% of the class got it right", "rank_n": "You are #{n}", "lead": "You are in the lead!",
        "behind": "Next up: {name}, {d} points ahead.",
        "auto": "Auto advance", "sound": "Sound",
        "home_title": "Learn biostatistics by playing",
        "home_lead": "Enter the PIN and a nickname to join.",
        "teacher": "Host a game (lecturer)", "practise": "Practise alone",
        "practise_set": "Same questions for everyone", "set_n": "Question set {n}",
        "joje_hi": "I'm Joje. After every question we'll look at the reason together.",
        "this_round": "this round", "answer_on_phone": "Answer on your phone",
        "lobby_wait": "The question will appear on your phone when the lecturer starts.",
    },
}


def t(lang, key, **kw):
    s = T[lang][key]
    return s.format(**kw) if kw else s


def topic_name(lang, topic, week=True):
    """"Week 3: Normal distribution ..." (week=False: without the week number)."""
    name = TOPIC_NAME[lang][topic]
    return f"{t(lang, 'week', n=WEEKS.index(topic) + 1)}: {name}" if week and topic in WEEKS else name


def group_name(lang, group):
    """Label of a report-card bar: variable type, week or subtopic."""
    if group in TYPE_NAME[lang]:
        return TYPE_NAME[lang][group]
    return topic_name(lang, group) if group in WEEKS else TAG_NAME[lang][group]


def item_name(lang, item_id):
    return ITEM_BY_ID[item_id][lang]


def values(lang, item_id):
    return ITEM_BY_ID[item_id]["vals_" + lang]


def type_lower(lang, ty):
    return TYPE_NAME[lang][ty].lower()


def tf_statement(lang, q):
    if "text" in q:
        return q["text"]
    ty = type_lower(lang, q["claim"])
    art = "an" if ty[0] in "aeiou" else "a"
    return t(lang, "tf_stmt", name=item_name(lang, q["item"]), type=ty, art=art)


def option_label(lang, q, opt):
    """Text on an answer button."""
    if "labels" in q:
        return q["labels"][opt]
    if q["mode"] == "tf":
        return t(lang, opt)
    if q["mode"] == "ladder":
        vals = values(lang, q["item"])
        return " → ".join(vals[i] for i in q["orders"][opt])
    return TYPE_NAME[lang][opt]


def why_text(lang, q):
    """Title and paragraphs for the 'Why?' card."""
    if "text" in q:  # weekly question
        title = t(lang, "stmt_" + q["answer"]) if q["mode"] == "tf" else q["labels"][q["answer"]]
        return title, [q["why"]]
    it = ITEM_BY_ID[q["item"]]
    name = it[lang]
    ty = q["type"]
    parts = []
    if q["mode"] == "tf":
        if q["answer"] == "true":
            title = t(lang, "tf_true", name=name, type=type_lower(lang, ty))
        else:
            title = t(lang, "tf_false", name=name, type=type_lower(lang, q["claim"]), real=type_lower(lang, ty))
    elif q["mode"] == "ladder":
        title = t(lang, "ladder_ok", order=" → ".join(values(lang, q["item"])))
        parts.append(t(lang, "ladder_rule"))
        v = values(lang, q["item"])
        parts.append(t(lang, "ladder_gap", a=v[0], b=v[1], c=v[-2], d=v[-1]))
        return title, parts
    else:
        title = f"{name}: {TYPE_NAME[lang][ty]}"
    parts.append(RULE[lang][ty])
    if q["mode"] == "trap":
        parts.append(TRAP_NOTE[lang][ty])
    if it.get("note_" + lang):
        parts.append(it["note_" + lang])
    return title, parts


def examples_text(lang, item_id):
    it = ITEM_BY_ID[item_id]
    return ", ".join(it["vals_" + lang]) if "vals_" + lang in it else it["examples"]
