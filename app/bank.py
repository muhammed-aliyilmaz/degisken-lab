"""Question bank and game builder.

Item source: "type pf variables.docx" (4 types x 10 variables).
A game draws N items per type (default 3 -> 12 questions) and gives each
item a question mode, so the modes are mixed and balanced.
Questions are stored language-neutral; the UI renders them in TR or EN.
"""
import random

TYPES = ["nom", "ord", "dis", "con"]
MODES = ["box", "detective", "trap", "tf"]
TIME_LIMIT = {"box": 20, "detective": 20, "trap": 25, "tf": 15}
EXTRA_TRAPS = 2  # extra trap questions on top of 3 per type
# items that make good traps (numbers that are labels, rounded measures, large counts)
TRAP_PREF = ["age", "trialn", "diab", "asa", "stage", "rh", "temp", "bmi", "children", "teeth", "blood", "health"]
N_ROWS = 5  # rows in the data table (detective / trap)
# realistic category shares for sampled patients
WEIGHTS = {"rh": [85, 15], "blood": [42, 16, 7, 35], "disease": [30, 70]}
# false claims in True/False use the mix-ups students really make
PLAUSIBLE = {"nom": ["ord"], "ord": ["nom", "dis"], "dis": ["con", "ord"], "con": ["dis"]}


def cat(id_, type_, en, tr, vals_en, vals_tr, note_en="", note_tr=""):
    return dict(id=id_, type=type_, en=en, tr=tr, vals_en=vals_en, vals_tr=vals_tr,
                note_en=note_en, note_tr=note_tr)


def num(id_, type_, en, tr, examples, gen, note_en="", note_tr="", row_en="Patient", row_tr="Hasta"):
    return dict(id=id_, type=type_, en=en, tr=tr, examples=examples, gen=gen,
                note_en=note_en, note_tr=note_tr, row_en=row_en, row_tr=row_tr)


ITEMS = [
    # ---- 1. Nominal ----
    cat("blood", "nom", "Blood group", "Kan grubu", ["A", "B", "AB", "O"], ["A", "B", "AB", "O"]),
    cat("marital", "nom", "Marital status", "Medeni durum",
        ["Single", "Married", "Divorced", "Widowed"], ["Bekâr", "Evli", "Boşanmış", "Dul"]),
    cat("smoking", "nom", "Smoking status", "Sigara içme durumu",
        ["Never smoker", "Former smoker", "Current smoker"], ["Hiç içmemiş", "Bırakmış", "Halen içiyor"]),
    cat("rh", "nom", "Rh factor", "Rh faktörü", ["Positive", "Negative"], ["Pozitif", "Negatif"],
        "Positive and negative sound like a direction, but they only name two groups: a two-category (dichotomous) nominal variable.",
        "Pozitif ve negatif bir yön gibi görünür, ama yalnızca iki grubu adlandırır: iki kategorili (dikotom) nominal değişken."),
    cat("treat", "nom", "Treatment group", "Tedavi grubu",
        ["Placebo", "Drug A", "Drug B"], ["Plasebo", "İlaç A", "İlaç B"]),
    cat("disease", "nom", "Disease status", "Hastalık durumu", ["Present", "Absent"], ["Var", "Yok"]),
    cat("eye", "nom", "Eye color", "Göz rengi", ["Brown", "Blue", "Green"], ["Kahverengi", "Mavi", "Yeşil"]),
    cat("diab", "nom", "Type of diabetes", "Diyabet tipi",
        ["Type 1", "Type 2", "Gestational"], ["Tip 1", "Tip 2", "Gestasyonel"],
        "\"Type 1\" and \"Type 2\" carry numbers, but Type 2 is not \"more\" than Type 1.",
        "\"Tip 1\" ve \"Tip 2\" sayı taşır, ama Tip 2, Tip 1'den \"fazla\" değildir."),
    cat("delivery", "nom", "Mode of delivery", "Doğum şekli", ["Vaginal", "Cesarean"], ["Vajinal", "Sezaryen"]),
    cat("death", "nom", "Cause of death", "Ölüm nedeni",
        ["Cardiovascular disease", "Cancer", "Infection"], ["Kardiyovasküler hastalık", "Kanser", "Enfeksiyon"]),
    # ---- 2. Ordinal (values listed from lowest to highest) ----
    cat("pain", "ord", "Pain severity", "Ağrı şiddeti",
        ["Mild", "Moderate", "Severe"], ["Hafif", "Orta", "Şiddetli"]),
    cat("stage", "ord", "Cancer stage", "Kanser evresi",
        ["Stage I", "Stage II", "Stage III", "Stage IV"], ["Evre I", "Evre II", "Evre III", "Evre IV"],
        "Stage IV is worse than Stage II, but not \"twice as bad\".",
        "Evre IV, Evre II'den kötüdür ama \"iki kat kötü\" değildir."),
    cat("edu", "ord", "Education level", "Eğitim düzeyi",
        ["Primary", "Secondary", "University"], ["İlköğretim", "Ortaöğretim", "Üniversite"]),
    cat("satis", "ord", "Patient satisfaction", "Hasta memnuniyeti",
        ["Very dissatisfied", "Dissatisfied", "Neutral", "Satisfied", "Very satisfied"],
        ["Hiç memnun değil", "Memnun değil", "Kararsız", "Memnun", "Çok memnun"]),
    cat("sev", "ord", "Disease severity", "Hastalık şiddeti",
        ["Mild", "Moderate", "Severe"], ["Hafif", "Orta", "Ağır"]),
    cat("consc", "ord", "Level of consciousness", "Bilinç düzeyi",
        ["Comatose", "Stuporous", "Drowsy", "Alert"], ["Koma", "Stupor", "Uykuya eğilimli", "Uyanık"]),
    cat("asa", "ord", "ASA physical status", "ASA fiziksel durum sınıfı",
        ["ASA I", "ASA II", "ASA III", "ASA IV", "ASA V", "ASA VI"],
        ["ASA I", "ASA II", "ASA III", "ASA IV", "ASA V", "ASA VI"],
        "Risk rises with the ASA class, but we cannot assume equal steps between classes.",
        "ASA sınıfı yükseldikçe risk artar, ama sınıflar arasındaki adımların eşit olduğu varsayılamaz."),
    cat("func", "ord", "Functional dependency", "Fonksiyonel bağımlılık",
        ["Independent", "Partially dependent", "Fully dependent"], ["Bağımsız", "Kısmen bağımlı", "Tam bağımlı"]),
    cat("resp", "ord", "Treatment response", "Tedaviye yanıt",
        ["No response", "Partial response", "Complete response"], ["Yanıt yok", "Kısmi yanıt", "Tam yanıt"]),
    cat("health", "ord", "Self-rated health", "Algılanan sağlık durumu",
        ["Poor", "Fair", "Good", "Very good", "Excellent"], ["Kötü", "Orta", "İyi", "Çok iyi", "Mükemmel"]),
    # ---- 3. Discrete ----
    num("children", "dis", "Number of children", "Çocuk sayısı", "0, 1, 2, 3", ("int", 0, 5)),
    num("admit", "dis", "Number of hospital admissions", "Hastaneye yatış sayısı", "0, 1, 2, 3", ("int", 0, 6)),
    num("preg", "dis", "Number of pregnancies", "Gebelik sayısı", "0, 1, 2, 3", ("int", 0, 6)),
    num("meds", "dis", "Number of medications", "Kullanılan ilaç sayısı", "1, 2, 3, 4", ("int", 1, 9)),
    num("teeth", "dis", "Number of missing teeth", "Eksik diş sayısı", "0, 1, 2, 3", ("int", 0, 12)),
    num("surg", "dis", "Number of surgical procedures", "Geçirilen cerrahi işlem sayısı", "0, 1, 2, 3", ("int", 0, 4)),
    num("asthma", "dis", "Number of asthma attacks", "Astım atağı sayısı", "0, 1, 2, 3", ("int", 0, 8)),
    num("nodes", "dis", "Number of metastatic lymph nodes", "Metastatik lenf nodu sayısı", "0, 1, 2, 3", ("int", 0, 10)),
    num("falls", "dis", "Number of falls in the past year", "Son bir yıldaki düşme sayısı", "0, 1, 2, 3", ("int", 0, 5)),
    num("trialn", "dis", "Number of patients in a clinical trial", "Klinik çalışmadaki hasta sayısı", "50, 100, 150",
        ("choice", [40, 60, 80, 120, 150, 200, 250]),
        "Large numbers can still be counts: you cannot enrol 120.5 patients.",
        "Büyük sayılar da sayım olabilir: 120.5 hasta alınamaz.",
        row_en="Trial", row_tr="Çalışma"),
    # ---- 4. Continuous ----
    num("weight", "con", "Body weight (kg)", "Vücut ağırlığı (kg)", "65.4, 72.8", ("float", 72, 12, 45, 120)),
    num("height", "con", "Height (cm)", "Boy (cm)", "165.3, 178.6", ("float", 168, 9, 150, 195)),
    num("temp", "con", "Body temperature (°C)", "Vücut sıcaklığı (°C)", "36.5, 37.8", ("float", 37.0, 0.5, 35.8, 39.5)),
    num("sbp", "con", "Systolic blood pressure (mmHg)", "Sistolik kan basıncı (mmHg)", "120.5, 135.2",
        ("float", 125, 15, 90, 180)),
    num("glu", "con", "Blood glucose level (mg/dL)", "Kan şekeri düzeyi (mg/dL)", "95.4, 110.8",
        ("float", 105, 20, 70, 200)),
    num("chol", "con", "Serum cholesterol level (mg/dL)", "Serum kolesterol düzeyi (mg/dL)", "185.6, 210.3",
        ("float", 195, 30, 130, 290)),
    num("bmi", "con", "Body mass index (kg/m²)", "Beden kütle indeksi (kg/m²)", "22.4, 28.7", ("float", 25.5, 4, 17, 40)),
    num("hb", "con", "Hemoglobin level (g/dL)", "Hemoglobin düzeyi (g/dL)", "12.6, 14.2", ("float", 13.4, 1.5, 9, 17)),
    num("age", "con", "Age (years)", "Yaş (yıl)", "25.4, 42.8", ("float", 45, 15, 18, 89),
        "We often write age in whole years, but time itself is continuous.",
        "Yaşı çoğu zaman tam yıl olarak yazarız, ama zamanın kendisi süreklidir."),
    num("surgdur", "con", "Duration of surgery (minutes)", "Ameliyat süresi (dakika)", "45.5, 82.3",
        ("float", 90, 35, 20, 240)),
]
ITEM_BY_ID = {it["id"]: it for it in ITEMS}


def _gen_value(rng, gen, rounded=False):
    kind = gen[0]
    if kind == "int":
        return rng.randint(gen[1], gen[2])
    if kind == "choice":
        return rng.choice(gen[1])
    _, mean, sd, lo, hi = gen
    v = min(hi, max(lo, rng.gauss(mean, sd)))
    return int(round(v)) if rounded else round(v, 1)


def _assign_modes(rng, items):
    """Balanced random modes: each item gets the least-used eligible mode."""
    count = {m: 0 for m in MODES}
    out = {}
    order = items[:]
    rng.shuffle(order)
    for it in order:
        eligible = MODES
        low = min(count[m] for m in eligible)
        mode = rng.choice([m for m in eligible if count[m] == low])
        count[mode] += 1
        out[it["id"]] = mode
    return out


def _build_question(rng, it, mode):
    q = dict(item=it["id"], type=it["type"], mode=mode, limit=TIME_LIMIT[mode])
    categorical = it["type"] in ("nom", "ord")
    if mode in ("detective", "trap"):
        if categorical:
            k = len(it["vals_en"])
            w = WEIGHTS.get(it["id"])
            idx = rng.choices(range(k), weights=w, k=N_ROWS) if w else [rng.randrange(k) for _ in range(N_ROWS)]
            if len(set(idx)) == 1:  # show at least two categories
                idx[0] = (idx[0] + 1) % k
            q["rows"] = idx              # category index per row
            q["coded"] = mode == "trap"  # trap: show numeric codes 1..k
        else:
            vals = [_gen_value(rng, it["gen"], rounded=(mode == "trap" and it["type"] == "con"))
                    for _ in range(N_ROWS)]
            q["rows"] = vals
            if mode == "trap" and it["type"] == "dis":
                q["mean"] = round(sum(vals) / len(vals), 2)
                if float(q["mean"]).is_integer():  # make the decimal mean visible
                    vals[0] += 1
                    q["mean"] = round(sum(vals) / len(vals), 2)
    if mode == "tf":
        q["claim"] = it["type"] if rng.random() < 0.5 else rng.choice(PLAUSIBLE[it["type"]])
        q["options"] = ["true", "false"]
        q["answer"] = "true" if q["claim"] == it["type"] else "false"
    else:
        q["options"] = TYPES[:]
        q["answer"] = it["type"]
    return q


def order_questions(rng, qs, repeats):
    """Random order with few similar neighbours; repeats(a, b) counts what two neighbours share."""
    def cost(order):
        return sum(repeats(a, b) for a, b in zip(order, order[1:]))
    best = qs[:]
    for _ in range(300):
        rng.shuffle(qs)
        if cost(qs) < cost(best):
            best = qs[:]
        if cost(best) == 0:
            break
    return best


def build_game(seed, n_per_type=3, extra_traps=EXTRA_TRAPS):
    rng = random.Random(seed)
    items = []
    for t in TYPES:
        items += rng.sample([it for it in ITEMS if it["type"] == t], n_per_type)
    modes = _assign_modes(rng, items)
    qs = [_build_question(rng, it, modes[it["id"]]) for it in items]
    used = {it["id"] for it in items}
    pool = [ITEM_BY_ID[i] for i in TRAP_PREF if i not in used]
    rng.shuffle(pool)
    extra_types = set()
    for it in pool:
        if len(extra_types) >= extra_traps:
            break
        if it["type"] not in extra_types:
            extra_types.add(it["type"])
            qs.append(_build_question(rng, it, "trap"))
    best = order_questions(rng, qs, lambda a, b: (a["mode"] == b["mode"]) + (a["type"] == b["type"]))
    best[-1]["double"] = True  # last question counts double
    return best


if __name__ == "__main__":
    for q in build_game(42):
        print(q["type"], q["mode"], q["item"], q.get("answer"))
    assert len(ITEMS) == 40 and all(sum(i["type"] == t for i in ITEMS) == 10 for t in TYPES)
    for s in range(500):
        g = build_game(s)
        assert len(g) == 12 + EXTRA_TRAPS and all(sum(q["type"] == t for q in g) >= 3 for t in TYPES)
        assert sum(q["mode"] == "trap" for q in g) >= EXTRA_TRAPS and len({q["item"] for q in g}) == len(g)
    print("ok")
