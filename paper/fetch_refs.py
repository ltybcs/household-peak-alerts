"""Fetch bibliographic metadata for the cited works from Crossref and write refs.json."""
import json, time, re
from pathlib import Path
import requests

HERE = Path(__file__).resolve().parent
H = {"User-Agent": "jisca-manuscript/1.0 (mailto:student@example.com)"}

# key -> DOI, in the order used by the draft (r1..r43) plus works added for this version
DOIS = {
    "fan2017": "10.1016/j.enbuild.2017.02.030",
    "harikrishnan2025": "10.1016/j.epsr.2025.111476",
    "inala2025": "10.1080/01430750.2025.2577864",
    "jiang2021": "10.1109/TSG.2021.3091469",
    "zhao2023": "10.1109/TIM.2023.3305655",
    "lin2025": "10.1109/TPWRS.2024.3393926",
    "xia2022": "10.1109/TSG.2021.3132039",
    "botman2025": "10.1016/j.apenergy.2024.125168",
    "komatsu2020": "10.1016/j.enbuild.2020.110307",
    "nathan2026": "10.1038/s41598-026-71915-2",
    "haben2021": "10.1016/j.apenergy.2021.117798",
    "li2025": "10.1016/j.enbuild.2025.115909",
    "yang2022": "10.1016/j.apenergy.2021.118197",
    "grabner2023": "10.1109/TSG.2023.3264525",
    "lu2024": "10.1109/TSG.2024.3367766",
    "zhu2025": "10.1016/j.apenergy.2025.125419",
    "chauhan2025": "10.1007/s12046-025-02968-8",
    "jaiganesh2025": "10.1109/JIOT.2025.3590389",
    "cascone2023": "10.1016/j.bdr.2022.100360",
    "dai2026": "10.1016/j.rser.2025.116500",
    "mughees2021": "10.1016/j.eswa.2021.114844",
    "nie2024": "10.1002/for.3118",
    "zhang2024": "10.1109/TPWRS.2023.3289400",
    "xia2024": "10.1109/TSG.2023.3332281",
    "rasouli2025": "10.1007/s40998-025-00845-y",
    "portase2026": "10.1016/j.egyai.2026.100764",
        "geetha2021": "10.1007/s11042-021-10696-4",
    "roshan2024": "10.1016/j.segan.2023.101255",
    "gajowniczek2017": "10.15439/2017F168",
    "fu2022": "10.3389/fenrg.2022.944804",
    "lemos2021": "10.1016/j.apenergy.2021.117594",
    "massidda2023": "10.1016/j.apenergy.2023.121783",
    "ghimire2025": "10.1016/j.rser.2024.115097",
    "mashlakov2021": "10.1016/j.apenergy.2020.116405",
    "gilbert2023": "10.1016/j.segan.2023.100998",
    "jiangj2021": "10.1145/3441300",
    "cao2025": "10.1109/TIM.2025.3544349",
    "shajalal2024": "10.1016/j.techfore.2024.123588",
    "chatterjee2025": "10.1016/j.enbuild.2025.116002",
    "lian2022": "10.1109/LCSYS.2022.3183826",
    "pashaki2027": "10.1016/j.enbuild.2026.118561",
    "waseem2021": "10.1016/j.apenergy.2021.116761",
    "scheduling2023": "10.1016/j.energy.2022.125460",
    "scheduling2025": "10.1016/j.enbuild.2025.116030",
}

# non-Crossref entries: datasets and software, written by hand
MANUAL = {
    "hebrail": "G. Hebrail and A. Berard. Individual household electric power consumption. UCI Machine Learning Repository, 2006. Dataset. doi:10.24432/C58K54.",
    "kaiser2026": "K. Kaiser, M. Kreft, M. Gonzalez Vaya, and G. Hug. Dataset on residential electricity load profiles in Switzerland. Zenodo, 2026. Dataset. doi:10.5281/zenodo.21398769.",
    "ke2017": "G. Ke, Q. Meng, T. Finley, T. Wang, W. Chen, W. Ma, Q. Ye, and T.-Y. Liu. LightGBM: a highly efficient gradient boosting decision tree. In Advances in Neural Information Processing Systems 30 (NIPS 2017), pages 3146-3154, 2017.",
    "pedregosa2011": "F. Pedregosa, G. Varoquaux, A. Gramfort, et al. Scikit-learn: machine learning in Python. Journal of Machine Learning Research, 12:2825-2830, 2011.",
    "moon2020": "H.-J. Moon, S.-J. Bu, and S.-B. Cho. Learning disentangled representation of residential power demand peak via convolutional-recurrent triplet network. In 2020 IEEE International Conference on Data Mining Workshops (ICDMW), pages 757-761, 2020. doi:10.1109/ICDMW51313.2020.00110.",
    "harris2020": "C. R. Harris, K. J. Millman, S. J. van der Walt, et al. Array programming with NumPy. Nature, 585(7825):357-362, 2020. doi:10.1038/s41586-020-2649-2.",
}


def initials(given):
    out = []
    for part in re.split(r"[\s.]+", given.strip()):
        if not part:
            continue
        if "-" in part:
            out.append("-".join(p[0] + "." for p in part.split("-") if p))
        else:
            out.append(part[0] + ".")
    return " ".join(out)


def fmt_authors(auth):
    names = [f"{initials(a.get('given', ''))} {a.get('family', '').strip()}".strip() for a in auth]
    if len(names) == 0:
        return ""
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + ", and " + names[-1]


def clean(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    s = s.replace("&amp;", "&").replace("\u2013", "-").replace("\u2014", "-").strip()
    return re.sub(r"\s+", " ", s)


def oa_authors(auth):
    names = []
    for a in auth:
        dn = (a.get("author") or {}).get("display_name", "").strip()
        parts = dn.split()
        if len(parts) < 2:
            names.append(dn)
            continue
        family = parts[-1]
        given = " ".join(parts[:-1])
        names.append(f"{initials(given)} {family}")
    if not names:
        return ""
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + ", and " + names[-1]


# volume year as printed in the journal issue (verified against Crossref "issued" dates)
YEAR = {"lin2025": 2025, "xia2022": 2022, "yang2022": 2022, "cascone2023": 2023, "dai2026": 2026,
        "zhang2024": 2024, "xia2024": 2024, "roshan2024": 2024, "ghimire2025": 2025, "pashaki2027": 2027,
        "scheduling2023": 2023}


def main():
    refs = {k: dict(text=v) for k, v in MANUAL.items()}
    for k, doi in DOIS.items():
        w = None
        for attempt in range(4):
            try:
                r = requests.get(f"https://api.openalex.org/works/https://doi.org/{doi}",
                                 params={"mailto": "student@example.com"}, timeout=30)
                w = r.json()
                break
            except Exception as e:
                time.sleep(2 + attempt * 2)
        if w is None or "id" not in w:
            print("FAILED", k, doi)
            continue
        au = oa_authors(w.get("authorships", []))
        title = clean(w.get("title") or "").rstrip(".")
        cont = clean(((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "")
        year = YEAR.get(k, w.get("publication_year"))
        b = w.get("biblio") or {}
        vol, issue, fp, lp = b.get("volume"), b.get("issue"), b.get("first_page"), b.get("last_page")
        loc = cont
        if vol:
            loc += f", {vol}" + (f"({issue})" if issue else "")
            if fp:
                loc += f":{fp}-{lp}" if lp and lp != fp else f":{fp}"
        elif fp:
            loc += f", {fp}"
        text = f"{au}. {title}. {loc}, {year}. doi:{doi}."
        refs[k] = dict(text=text, year=year, venue=cont, doi=doi, title=title)
        print(f"{k:18s} {year} {cont[:45]:45s} {title[:60]}")
    json.dump(refs, open(HERE / "refs.json", "w", encoding="utf8"), indent=1, ensure_ascii=False)
    print("saved", len(refs), "entries")


if __name__ == "__main__":
    main()
