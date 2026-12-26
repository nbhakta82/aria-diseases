"""The team's drug codes for leukemia: what each stands for. (drug, dose as the guideline writes it, per m2 or kg)"""
CODES = {
    "VL1.5": ("vincristine", 1.5, "m2"), "Vc5": ("vincristine", 0.05, "kg"),
    "DX6": ("dexamethasone", 3, "m2"), "DX10": ("dexamethasone", 5, "m2"), "DX20": ("dexamethasone", 10, "m2"), "Dx5": ("dexamethasone", 5, "m2"),
    "Dex0.1": ("dexamethasone", 0.1, "kg"), "Dex0.17": ("dexamethasone", 0.17, "kg"), "Dex0.33": ("dexamethasone", 0.33, "kg"),
    "PN40": ("prednisone", 20, "m2"), "PN60": ("prednisone", 30, "m2"), "Pred0.67": ("prednisone", 0.67, "kg"), "Pred1": ("prednisone", 1, "kg"),
    "DN25": ("daunorubicin", 25, "m2"), "DN30": ("daunorubicin", 30, "m2"), "Dau0.83": ("daunorubicin", 0.83, "kg"), "Dau1": ("daunorubicin", 1, "kg"),
    "D25": ("doxorubicin", 25, "m2"), "DL30": ("doxorubicin", 30, "m2"), "Dox0.83": ("doxorubicin", 0.83, "kg"), "Dox1": ("doxorubicin", 1, "kg"),
    "PAS2500": ("pegaspargase", 2500, "m2"), "PEG2500": ("pegaspargase", "table", "m2"),
    "CL1000": ("cyclophosphamide", 1000, "m2"), "CL500": ("cyclophosphamide", 500, "m2"), "CL200": ("cyclophosphamide", 200, "m2"),
    "Cy33": ("cyclophosphamide", 33, "kg"), "Cy17": ("cyclophosphamide", 17, "kg"), "Cy6.7": ("cyclophosphamide", 6.7, "kg"),
    "AR75": ("cytarabine", 75, "m2"), "ARL2000": ("cytarabine", 2000, "m2"), "IARAC2.5": ("cytarabine", 2.5, "kg"), "IARAC67": ("cytarabine", 67, "kg"),
    "HML5": ("methotrexate-iv", 5000, "m2"), "HML2": ("methotrexate-iv", 2000, "m2"), "HM170": ("methotrexate-iv", 170, "kg"), "HM67": ("methotrexate-iv", 67, "kg"),
    "ME1": ("methotrexate-escalating", 100, "m2"), "ME2.1": ("methotrexate-escalating", "2/3 MTD", "m2"),
    "IMESC1": ("methotrexate-escalating", 3.3, "kg"), "IMESC2.1": ("methotrexate-escalating", "2/3 MTD", "kg"),
    "MTX20": ("methotrexate-po", 20, "m2"), "IMTX": ("methotrexate-po", 0.67, "kg"),
    "MP25": ("mercaptopurine", 25, "m2"), "MP50": ("mercaptopurine", 50, "m2"), "MP60": ("mercaptopurine", 60, "m2"), "MP75": ("mercaptopurine", 75, "m2"),
    "IMP25": ("mercaptopurine", 0.83, "kg"), "IMP50": ("mercaptopurine", 1.7, "kg"), "IMP60": ("mercaptopurine", 2, "kg"), "IMP75": ("mercaptopurine", 2.5, "kg"),
    "TG60": ("thioguanine", 60, "m2"), "ITG2": ("thioguanine", 2, "kg"), "NEL650": ("nelarabine", 650, "m2"), "NEL22": ("nelarabine", 22, "kg"),
    "BL15": ("blinatumomab", 15, "m2"), "IM340": ("imatinib", 340, "m2"),
    "ETL100": ("etoposide", 100, "m2"), "Et3.3": ("etoposide", 3.3, "kg"), "IFOSL800": ("ifosfamide", 800, "m2"), "iI27": ("ifosfamide", 27, "kg"),
    "MBCL70": ("mesna", 70, "m2"), "iMBC2.3": ("mesna", 2.3, "kg"), "MBIL300": ("mesna", 300, "m2"), "iMBI10": ("mesna", 10, "kg"),
    "GCSF5": ("filgrastim", 5, "kg"), "FA15": ("calcium-folinate", 15, "m2"),
    "ITM": ("it-methotrexate", None, None), "ITM FA": ("it-methotrexate", "with calcium folinate", None),
    "hdITA": ("it-cytarabine-high", None, None), "ldITA": ("it-cytarabine-low", None, None), "ITMHACOG": ("it-triple", None, None), "ITMHA": ("it-triple", None, None),
}
BY_DOSE = {}
for code, (drug, dose, per) in CODES.items():
    BY_DOSE.setdefault((drug, dose, per), code)


def code_for(row, infant, rescue=False):
    """The team's code for a row of the guideline, or None if there is none. rescue: folinic acid is given after each IT methotrexate."""
    drug = row["drug"]
    if drug.startswith("it-"):
        return "ITM FA" if rescue and drug == "it-methotrexate" else {"it-methotrexate": "ITM", "it-cytarabine-high": "hdITA", "it-cytarabine-low": "ldITA", "it-triple": "ITMHACOG"}[drug]
    dose = row.get("infantDose") if infant and row.get("infantDose") else row.get("dose") or {}
    if dose.get("table"):
        return "PEG2500"
    if dose.get("fromIM1"):
        return "IMESC2.1" if infant else "ME2.1"
    if drug == "dexamethasone" and "prior to START of BLIN" in row["text"]:
        return "Dex0.17" if infant and not row.get("infantDose") else "Dx5"  # an infant dose here is by body surface area (question 28)
    amount = 0.83 if (drug, dose.get("amount")) == ("mercaptopurine", 0.8) else dose.get("amount")
    return BY_DOSE.get((drug, amount, dose.get("per")))
