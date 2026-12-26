"""The questions for the content experts on ALL, written to src/host/review-form.json. Numbers are permanent: add at the end.
Rules for a question: docs/QUESTIONS.md. Run: python3 pipeline/questions_ALL.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
Q = []
T = "/acute-lymphoblastic-leukemia/treatment-plan/"


def ask(id, area, title, now, question, same, options, recommended, why, more, example, detail, matters=False, sure=True, to=None, linked=()):
    Q.append({"number": len(Q) + 1, "id": id, "area": area, "matters": matters, "type": "choice", "title": title, "now": now, "ask": question, "same": same,
              "options": [{"text": o[0], "changes": o[1], **({"note": o[2]} if len(o) > 2 else {})} for o in options],
              "recommended": recommended, "sure": sure, "why": why, "more": more, "example": example, "detail": detail, "linked": list(linked), "to": to, "covers": []})


FIX = "The course list is corrected, and the pages stay as they are."
ask("counts", "Starting and timing", "Blood counts needed to start a course after induction",
    "The pages ask for a neutrophil count (ANC) of at least 750 and platelets of at least 75,000, as the guideline does. Your course list asks for 1,000 and 100,000 in nearly all courses after consolidation.",
    "Which counts should a child reach before the next course starts?", "The drugs and doses stay the same.",
    [("ANC 750 and platelets 75,000, as in the guideline", FIX), ("ANC 1,000 and platelets 100,000", "Courses start later on the pages, and the guideline text needs a correction.", "Say where this comes from")],
    0, "Guideline page 134 and the same sentence under every group of regimen tables: 'ANC ≥750/µL and plt ≥75k/µL'.",
    "BFM high risk blocks and Protocol III have rules of their own. The pages show those where the guideline gives them.",
    "A child finishes consolidation with ANC 800 and platelets 80,000. By the guideline the next course starts. By the course list it waits.",
    "Column 'Criteria to Start' of the tab Chemo Cycle_data; Version 2 of 24 December: 210 courses. For consolidation the list has 750 and 75,000.", True, to=T + "ALL-C-COG-B2/2")
ask("nelarabine", "Drugs and doses", "T-cell ALL in strata D and E when nelarabine is not available",
    "The pages show the course printed in the guideline with nelarabine crossed out, and its instruction to give the other drugs 7 days earlier. The days are not changed on the page. Your course list uses the stratum C course (CC-CON-009) instead; version 2 now does so for stratum D too.",
    "Which course should children in strata D and E get when nelarabine is not available?", "Plans for sites that have nelarabine do not change.",
    [("The nelarabine course without nelarabine, with the other drugs moved earlier", "The days must then be written out. Please give them, or say who can.", "Give the days, or who will write them"), ("The stratum C course", "These children get one part of cyclophosphamide and cytarabine in consolidation instead of two. The guideline needs a sentence that says so.")],
    None, "The guideline says 7 days earlier (note under the tables, pages 147 and 151). Its timing table starts the next phase on day 57 instead of 78, which is 21 days earlier. The two do not fit, so we suggest nothing.",
    "With nelarabine, consolidation has two parts and lasts 77 days. The stratum C course has one part and lasts 28 days.",
    "Plan ALL-D-COG-T1: cyclophosphamide stands on days 8 and 50 with nelarabine. Moved by 7 days this is day 1 and day 43. By the timing table it would be day 1 and day 29.",
    "Plans ALL-D-COG-T1, T4, I6 and ALL-E-COG-T1, T4, I6. Your courses CC-CON-009, CC-CON-036-INF, CC-DIP2-005, CC-DIP2-017-INF. On the pages the guideline's version has the same ID with a letter.", True, to=T + "ALL-D-COG-T1/2")
ask("doxorubicin", "Drugs and doses", "Doxorubicin for favorable high risk in strata D and E",
    "The pages give doxorubicin on days 1, 8 and 15 of delayed intensification. Your course list leaves it out for favorable high risk in all strata.",
    "Should children with favorable high risk get doxorubicin in strata D and E?", "In stratum C it is left out in both.",
    [("Yes, give it in strata D and E", FIX), ("No, leave it out there too", "These children get 75 mg/m² less doxorubicin. The guideline tables need a note.", "Say where this comes from")],
    0, "The guideline writes 'Omit' only in the stratum C tables (page 141). The tables for D and E include doxorubicin without an exception (pages 145, 149, 176 and 180).",
    "Page 62 of the guideline explains the omission for stratum C sites.", "Plan ALL-D-COG-B3: with doxorubicin the total is 75 mg/m² in this phase.",
    "Plans ALL-D-COG-B3, D7 and ALL-E-COG-B3, D7. Courses CC-DIP1-003 and CC-DIP1-006.", True, to=T + "ALL-D-COG-B3/4")
ask("radiotherapy", "Radiotherapy", "Cranial radiotherapy in B-cell ALL, strata C, D and E",
    "The pages show no cranial radiotherapy for standard risk B-cell ALL, and for high risk only if there is CNS 3 disease, in maintenance. Your cards for many of these plans give it to every child of 2 years or older, during consolidation.",
    "Which children with B-cell ALL on the COG plans should get cranial radiotherapy in strata C, D and E?", "Always only from the age of 2 years. Strata A and B do not change: there the guideline gives it more widely.",
    [("Only high risk with CNS 3, from the age of 2 years, in maintenance cycle 1, as in the guideline", "The cards are corrected. Children without CNS 3 get no routine radiotherapy."), ("Something wider", "More children are irradiated, and the guideline needs a correction.", "Say who, when and how much")],
    0, "Always from the age of 2 years. The regimen tables (pages 140, 141, 144, 145, 148 and 149) and page 109: no patient with B-cell ALL gets preventive cranial radiotherapy.",
    "The same sentence appears on the cards of strata A and B, where it is right. Page 108 leaves sites the option of 12 to 18 Gy where too few intrathecal treatments can be given; this question is not about that.",
    "A 4-year-old with standard risk and CNS 1 in stratum D, plan ALL-D-COG-B1: the card gives radiotherapy in weeks 3 and 4 of consolidation, the guideline gives none.",
    "Cards of ALL-C-COG-B1 to B5, ALL-D-COG-B1, B3, B4 and ALL-E-COG-B1, B3, B4. For the Down syndrome plans see the next question.", True, to=T + "ALL-D-COG-B1", linked=["radiotherapy-down"])
ask("radiotherapy-down", "Radiotherapy", "When to give cranial radiotherapy in Down syndrome with CNS 3 disease",
    "The pages give it in the first 4 weeks of maintenance cycle 1 for high risk B-cell ALL, strata C, D and E. Your cards give it in weeks 3 and 4 of consolidation.",
    "When should a child with Down syndrome, high risk B-cell ALL and CNS 3 disease get cranial radiotherapy?", "The dose, 1800 cGy, and the age, 2 years or older, are the same in both.",
    [("In maintenance cycle 1, as in the guideline", FIX), ("In weeks 3 and 4 of consolidation", "Radiotherapy moves to an earlier phase on the pages, and the guideline needs a correction.")],
    0, "Guideline pages 172, 176 and 180, table column Maintenance.", "Page 108 gives the reason: children with Down syndrome are more sensitive to methotrexate, so radiotherapy should not come before it.",
    "Plan ALL-D-COG-D4, a 5-year-old with CNS 3.", "Cards of ALL-C, D and E-COG-D3, D4 and D7.", True, to=T + "ALL-D-COG-D4", linked=["radiotherapy"])
ask("down-cns3", "Down syndrome", "CNS 3 disease in Down syndrome: extra spinal treatment in induction",
    "The pages show the guideline's extra intrathecal doses for CNS 3 disease in induction. Your course list had only days 8 and 29. Version 2 has one line instead, 'Intrathecal Down', without days, and refers to the information button.",
    "Should children with Down syndrome and CNS 3 disease get the guideline's extra intrathecal doses in induction?", "Children with CNS 1 or 2 are not affected.",
    [("Yes, as in the guideline", "The pages stay as they are. The drug file of the website needs an entry 'Intrathecal Down' with these days, or the course list gets the single lines."), ("No", "Children with CNS 3 get fewer intrathecal doses in induction. The guideline needs a correction.", "Say why")],
    0, "Guideline pages 165, 166, 168, 169, 172, 173, 176, 177, 180 and 181: CNS 3 gets methotrexate on days 15 and 22, or cytarabine twice weekly.",
    "For children without Down syndrome the course list has this under the information button.", "Plan ALL-C-COG-D4: a child with CNS 3 would get 2 instead of 4 intrathecal methotrexate doses after the first one.",
    "Courses CC-IND-008, 009, 010 and the infant courses 045, 046, 047.", True, to=T + "ALL-C-COG-D4/1")
ask("down-day29", "Down syndrome", "Day 29 intrathecal methotrexate in Down syndrome maintenance",
    "This is about high risk B-cell and T-cell ALL on the COG plans. The pages show a dose on day 29 of the first 2 cycles (T-cell: 4 cycles) for children who do not get radiotherapy. The drug rows of your course list have day 1 only.",
    "Should these children get intrathecal methotrexate on day 29 as well as on day 1?", "Day 1 of every cycle stays.",
    [("Yes, with its condition, as in the guideline", FIX), ("No, day 1 only", "These children get 2 to 4 fewer intrathecal doses.", "Say why")],
    0, "Guideline pages 165, 166, 168, 169, 172, 173, 176, 177, 180 and 181, column Maintenance. Standard risk has no day 29; for the exception in stratum E see question 25.", "In a second tab of your workbook the sentence still stands in a separate column, so it may only have been moved.",
    "Plan ALL-D-COG-D8, first maintenance cycle.", "Courses CC-MNT-016 to 021 and the infant courses 051 to 055.", to=T + "ALL-D-COG-D8/7")
ask("mtx-day57", "Drugs and doses", "Oral methotrexate on day 57 of maintenance with nelarabine",
    "The pages give oral methotrexate on days 8, 15, 22, 36, 43, 50, 57, 64, 71 and 78 of maintenance cycles 1 to 3. Your course list has the same days without day 57.",
    "Is day 57 missing by mistake?", "All other days are the same.",
    [("Yes, add day 57", FIX), ("No, it is left out on purpose", "Children get 9 instead of 10 doses in a cycle.", "Say why")],
    0, "Guideline page 146 (stratum D) and page 150 (stratum E).", "Day 57 is a vincristine day in these cycles.", "Plan ALL-D-COG-T2, maintenance cycles 1 to 3.",
    "Courses CC-MNT-015 and CC-MNT-050-INF.", to=T + "ALL-D-COG-T2/7", linked=["two-schedules"])
ask("two-schedules", "Drugs and doses", "For the course list: two schedules in one maintenance course",
    "With nelarabine, maintenance cycles 1 to 3 differ from cycle 4 and later. The pages show them as two courses. Your course list puts both schedules into one course, without saying which row belongs to which cycle.",
    "May we keep them as two separate courses?", "The drugs and days do not change.",
    [("Yes, two courses", "The course list gets one more course for each of the two."), ("No, one course", "Each row must then say for which cycles it is.")],
    0, "The guideline prints them as two schedules under two headings (pages 146 and 150).", "In one table, vincristine, prednisone, mercaptopurine and methotrexate would each stand twice, with different days.",
    "Plan ALL-D-COG-T5: vincristine on days 1 and 57, and again on days 1, 29 and 57.", "CC-MNT-015 and CC-MNT-050-INF. New: CC-MNT-015b and CC-MNT-050b-INF.", to=T + "ALL-D-COG-T5/7", linked=["mtx-day57"])
ask("infant-cytarabine", "Infants", "Cytarabine dose for infants on two BFM plans in stratum E",
    "The guideline gives 75 mg/m² of cytarabine here and no dose for infants. The pages therefore calculate nothing. Your course list gives 2.5 mg/kg.",
    "Is 2.5 mg/kg right for infants here?", "Children of 12 months or older get 75 mg/m² in any case.",
    [("Yes, 2.5 mg/kg", "The pages calculate it, and the guideline tables get the missing words."), ("No", "Please give the dose.", "Which dose")],
    0, "The guideline gives 2.5 mg/kg for the same drug and days in every other table (for example page 188), and page 127 asks for doses per kilogram in infants.",
    "It looks like words that were left out of the tables on pages 194 and 195.", "Plan ALL-E-BFM-I3: a baby of 8 kg would get 20 mg a day.", "Course CC-RIP2-005-INF.", to=T + "ALL-E-BFM-I3/5")
ask("infant-mp", "Infants", "Mercaptopurine for infants: 0.8 or 0.83 mg/kg",
    "Where children get 25 mg/m² of mercaptopurine, the guideline writes 0.8 mg/kg for infants in 13 places and 0.83 mg/kg in 14. The pages show what each table says.",
    "Which number should stand everywhere?", "Children of 12 months or older are not affected.",
    [("0.83 mg/kg", "One number everywhere."), ("0.8 mg/kg", "One number everywhere.")],
    None, "Both stand in the guideline. The difference is 4%, so we suggest nothing.", "25 divided by 30 is 0.83.",
    "A baby of 8 kg: 6.4 mg or 6.6 mg a day.", "BFM Protocol M and COG interim maintenance; code IMP25.", sure=False)
ask("it-age-one", "Infants", "Intrathecal dose on the first birthday",
    "The pages give a child under 1 year 6 mg of intrathecal methotrexate, and 8 mg from the first birthday, as the guideline does. The drug file for the website says '1 or under' for 6 mg, so a child of exactly 1 year fits two lines.",
    "Which dose should a child of exactly 1 year get?", "All other ages are the same.",
    [("8 mg, as in the guideline", "The drug file is corrected."), ("6 mg", "Say how a child of exactly 1 year is treated.", "Which dose")],
    0, "Guideline pages 109 and 110: '<1' and '1-1.99'.", "The same sign stands in the lines for cytarabine and triple therapy. Pegaspargase is another matter: page 127 says that dosing should not change in the middle of a course, so the pages keep the reduced infant dose until the course ends, although Table 33 gives the full dose from 12 months. Please say so if that is wrong.", "A child on the first birthday: 6 mg or 8 mg.",
    "IT Drug.xlsx, tabs ITM, ITM FA, hdITA, ldITA, ITMHACOG.")
ask("under-ten", "Starting and timing", "Induction for two high risk plans under 10 years",
    "Plans ALL-D-COG-B5 and ALL-E-COG-B5 are for children under 10 years with blinatumomab. In your list their induction is named but not written out. The pages use the one of the plan without blinatumomab, because the guideline prints the same drugs.",
    "May both plans share that induction?", "The plan for 10 years or older is complete.",
    [("Yes, it is the same course", "Nothing changes on the pages."), ("No", "Please say what differs.", "What differs")],
    0, "Guideline pages 145 and 158: the same drugs, doses and days.", "It is dexamethasone 5 mg/m² twice daily for 14 days with three other drugs.", "Plan ALL-D-COG-B5.", "CC-IND-005-LT10 is missing; CC-IND-004-LT10 is used.", to=T + "ALL-D-COG-B5/1")
ask("hdmtx-counts", "Starting and timing", "Counts before each high or intermediate dose of methotrexate: neutrophils or white cells",
    "The pages ask for neutrophils (ANC), as the guideline does. Your course list asks for the same number of white cells (WBC) in 15 courses.",
    "Which count decides?", "The numbers, 750 and 75,000 or 500 and 50,000, are the same.",
    [("Neutrophils (ANC)", FIX), ("White cells (WBC)", "Some children get the next dose earlier. The guideline needs a correction.")],
    0, "Guideline pages 141, 145, 184 and others: 'count-dependent ANC'. On page 184 this is the intermediate dose, on page 141 the high dose; both name ANC.", "White cells include neutrophils, so a white cell count of 750 can mean very few neutrophils.",
    "White cells 900, neutrophils 300: by the course list the dose is given, by the guideline it waits.", "15 courses of IM #1 and Protocol M.", to=T + "ALL-C-COG-B2/3")
ask("small-children", "Drugs and doses", "Small children of 12 months or older: calculated or fixed doses",
    "The pages calculate doses by body surface area from 12 months on. The drug files of the website use fixed doses below 0.6 m², which are lower for some drugs.",
    "Which should apply to leukemia for a child over 12 months and under 0.6 m²?", "Infants get doses per kilogram in any case.",
    [("Calculated by body surface area", "Leukemia needs its own lines in the drug files."), ("The fixed doses of the website", "Small children get lower doses than the guideline prints.")],
    0, "Guideline page 127 sets the change at 12 months of age and decides against dose banding.", "0.6 m² is about 13 to 14 kg, so this concerns many children between 1 and 3 years.",
    "Daunorubicin 25 mg/m² at 0.45 m²: 11 mg calculated.", "Bands below 0.6 m² in IV Drug.xlsx.", True, sure=False)
ask("resources", "Hospital resources", "For the web team: hospital resources that ARIA cannot check yet",
    "The guideline asks for broad-spectrum antibiotics from stratum B on, and for antifungals and intensive supportive care from stratum D on. ARIA's list of hospital resources has no equal entry, so a hospital without them could be placed too high.",
    "How should ARIA know whether a hospital has them?", "Platelets, ultrasound, CT and transplantation can be checked now.",
    [("Add three new entries to the resource list", "Hospitals must answer three more questions."), ("Use entries that exist", "No new questions, if they really mean the same.", "Which entries")],
    None, "The guideline names the need (Table 26, page 98) but not ARIA's entries, so we suggest nothing.", "Other diseases use the same list.", "A hospital with CT and platelets but no antifungals: ARIA would offer stratum D.",
    "Not mapped in ALL_DISEASE_STRATA_RESOURCE_MAP. Candidates: SC15, SC9, SC4.", True)
ask("infant-rt", "Infants", "Infants in strata A and B: radiotherapy later on",
    "In strata A and B many older children get preventive cranial radiotherapy. The guideline's section on infants does not say what happens when an infant reaches the age of 2. The pages show the general rule: radiotherapy waits until the age of 2, and is given only if that is reached by the start of maintenance.",
    "Should a child who started as an infant get this radiotherapy if the child turns 2 by the start of maintenance?", "No child under 2 years gets it, and nobody who turns 2 later (page 108).",
    [("Yes, like other children who turn 2", "Nothing changes on the pages."), ("No", "The note is taken off the infant plans, and the guideline gets a sentence.")],
    None, "The guideline is silent for infants, so we suggest nothing.", "It concerns few children: most who start as infants are not yet 2 years old when maintenance starts.", "A child diagnosed at 11 months whose courses were delayed and who turns 2 in the week before maintenance.",
    "Guideline section 11.2.4 (pages 126 to 128) and page 108.", sure=False)
ask("course-names", "Names", "For the web team: names for courses that had to be divided",
    "In " + str(len(json.loads((ROOT / "sources/ALL/course-ids.json").read_text(encoding="utf-8"))["split"])) + " cases two plans share one course in your list, but the guideline prints differences between them, mostly in a condition or a sentence. The pages give the second course the same ID with a letter.",
    "May we use these letters as permanent IDs?", "No drug or dose depends on the name.",
    [("Yes", "The IDs become permanent, and the web team gets them this way."), ("No, I will give other IDs", "Please send the list.", "How should they be named")],
    0, "It keeps your numbers and shows which courses belong together.", "Many of these courses were joined on 17 December when their comments were taken off.", "CC-MNT-016 and CC-MNT-016b.", "The list is in sources/ALL/course-ids.json.", sure=False)

ask("counts-protocol-3", "Starting and timing", "Blood counts needed after Protocol III",
    "The guideline gives two rules for the course after each Protocol III. The pages show the general one: neutrophils (ANC) 750 and platelets 75,000. The treatment table itself says 500 and 50,000, at least 1 week after the cycle.",
    "Which counts should a child reach after Protocol III?", "This concerns only the BFM high risk plans of strata D and E.",
    [("ANC 750 and platelets 75,000", "Nothing changes on the pages. The treatment table of the guideline needs a correction."), ("ANC 500 and platelets 50,000, at least 1 week after the cycle", "The next course can start earlier. The general sentence needs an exception.")],
    None, "Guideline pages 191 and 193 say different things for the same children, and so do pages 209 and 212, so we suggest nothing.", "It is the start of interim maintenance after cycles 1 and 2, and of maintenance after cycle 3.",
    "ANC 600 and platelets 60,000 on day 36: by the table the next course starts, by the general rule it waits.", "12.2.4, 12.2.6, 12.2.10, 12.2.12. Courses CC-IMT and CC-MNT of these plans.", to=T + "ALL-D-BFM-B2/8", linked=["counts"])
ask("maintenance-start", "Starting and timing", "Start of maintenance in favorable high risk",
    "Children with favorable high risk do not get the second interim maintenance. But the guideline counts the start of maintenance from it: 'Day 57 IM #2'. The pages say that no start day is given.",
    "On which day should maintenance start for them?", "The drugs of maintenance stay the same.",
    [("Day 64 of delayed intensification", "This is the day on which the second interim maintenance would have started."), ("Another day", "The pages and the guideline get the day you give.", "Which day")],
    0, "Guideline pages 143, 147, 151, 174 and 178. For T-cell ALL, which has no second interim maintenance either, the same pages say day 64.", "The blood counts of the general rule apply in any case.",
    "Plan ALL-C-COG-B3, a 4-year-old who finishes delayed intensification.", "Plans ALL-C, D and E-COG-B3 and D7.", to=T + "ALL-C-COG-B3/6")
ask("part-two-start", "Down syndrome", "T-cell ALL in Down syndrome: start of the second part of consolidation",
    "The pages start the second part on day 29, when its first drugs are given. The guideline prints under the same table that day 43 depends on the blood counts.",
    "Before the second part, on which day must the blood counts be checked: day 29 or day 43?", "The days of the drugs stay the same.",
    [("Day 29", "The guideline text is corrected."), ("Day 43", "The second part starts without a check of the counts, and pegaspargase on day 43 waits for them.")],
    0, "Guideline pages 177 and 181: cyclophosphamide and cytarabine of part 2 start on day 29.", "Day 43 fits the courses with nelarabine, which these children do not get.",
    "Plan ALL-D-COG-D8: neutrophils 300 on day 29.", "ALL-D and E-COG-D8 and IT3.", to=T + "ALL-D-COG-D8/3")
ask("it-after-rt", "Radiotherapy", "BFM high risk B-cell ALL: intrathecal methotrexate in maintenance after radiotherapy",
    "The pages give 6 intrathecal doses in maintenance to all these children, as the treatment table says. Another table of the guideline says that children with CNS 3 who got cranial radiotherapy get none.",
    "Should children with CNS 3 who got cranial radiotherapy have intrathecal methotrexate in maintenance?", "Children without radiotherapy are not affected.",
    [("Yes, as in the treatment table", "Nothing changes on the pages. The other table is corrected."), ("No", "The pages get the condition 'only without radiotherapy'.")],
    None, "Guideline pages 191 and 209 (treatment) and page 274 (Table 40) do not agree, so we suggest nothing.", "Both together can harm the brain more than one alone.",
    "Plan ALL-D-BFM-B2, a 6-year-old with CNS 3.", "Maintenance courses of ALL-D and E-BFM-B2 and B5.", sure=False, to=T + "ALL-D-BFM-B2/14", linked=["radiotherapy"])
ask("thioguanine", "Radiotherapy", "T-cell ALL: thioguanine for children who had radiotherapy in consolidation",
    "The guideline says 'No TG for patients receiving cRT' under the lines for CNS 3. The pages therefore leave out thioguanine only for CNS 3 with radiotherapy. Children with CNS 1 or 2 get radiotherapy earlier, in consolidation.",
    "Should children with CNS 1 or 2 who had radiotherapy in consolidation get thioguanine?", "All other drugs stay the same.",
    [("Yes, they get it", "Nothing changes on the pages."), ("No, leave it out for them too", "The pages extend the condition, and the guideline gets a clearer sentence.")],
    0, "The sentence stands only under CNS 3 (page 142), and Table 39 on page 274 speaks of CNS 3 only.", "In these children radiotherapy is finished weeks before thioguanine starts.",
    "Plan ALL-C-COG-T1, a 7-year-old with CNS 1 who got 1200 cGy.", "Delayed intensification part 2 of the COG T-cell plans.", sure=False, to=T + "ALL-C-COG-T1/5")
ask("infant-palliative", "Infants", "Infants in strata A and B: palliative treatment first",
    "The pages say on every infant plan of strata A and B that the guideline recommends palliative treatment unless KMT2A-g is identified, and show its palliative regimen. KMT2A-g (germline) means that there is no KMT2A rearrangement; these infants do better. The cards of your first version said this. Version 2 no longer does.",
    "Should this advice stand on the infant plans?", "The doses of the curative plans do not change.",
    [("Yes, as on the pages now", "The cards of the course list get the text back."), ("No, only in the guideline", "It is taken off the pages.", "Say why")],
    0, "Guideline Table 31, pages 124 and 125; page 122 explains KMT2A-g. For stratum C it says to consider palliative care if high risk features are present.", "It may have been lost when the cards were shortened.",
    "A 5-month-old in stratum A, KMT2A not tested.", "Cards of ALL-A-COG-IB and ALL-B-COG-I2, sentences above the infant tables of strata A, B and C; ALL-C-COG-I2 and ALL-C-BFM-I2.", True, to=T + "ALL-A-COG-IB")
ask("down-day-29", "Down syndrome", "Standard risk B-cell ALL with Down syndrome in stratum E: extra spinal treatment in maintenance",
    "The pages show, as the guideline prints it, intrathecal methotrexate on day 29 of the first 4 maintenance cycles for children who did not get cranial radiotherapy. In all other standard risk plans, with or without Down syndrome, there is no dose on day 29.",
    "Should this one group get the dose on day 29?", "The dose on day 1 of every cycle stays.",
    [("No, take it out", "These children get 4 intrathecal doses less, like the same children in strata C and D. The guideline is corrected.", "Why"), ("Yes, keep it", "Nothing changes on the pages. Please say why only stratum E has it.", "Why")],
    None, "Guideline page 179. The words are those of the T-cell row on page 181, and pages 171 and 175 do not have them, so it may be a copy, or meant. We suggest nothing.", "Your course list may show which was meant.",
    "Plan ALL-E-COG-D1, a 4-year-old in the first year of maintenance.", "Maintenance course of ALL-E-COG-D1. Found by comparing the same line in all tables.", True, sure=False, to=T + "ALL-E-COG-D1/7")
ask("infant-no-dose", "Infants", "Infants: calcium folinate",
    "For age under 12 months the guideline prints doses by weight for nearly all drugs, but not for calcium folinate (5 and 15 mg/m²). The pages show the printed dose and calculate nothing.",
    "How should calcium folinate be dosed under 12 months of age?", "Two other missing infant doses are questions 10 and 28.",
    [("By body surface area, as printed", "The pages calculate them by body surface area."), ("By weight, one thirtieth for each kilogram", "The pages calculate 0.17 or 0.5 mg/kg. The guideline gets the dose.")],
    None, "Page 127 says that all drugs by vein or mouth are changed to weight, except asparaginase, blinatumomab and imatinib. The tables do not do it for folinate, so we suggest nothing.", "For the rescue after methotrexate a dose that is too low is the greater danger.",
    "An infant of 7 months, 68 cm and 8 kg (0.39 m²): folinate 15 mg/m² is 5.9 mg by body surface area and 4 mg by weight.", "All infant plans with Down syndrome or with high-dose methotrexate.", sure=False, to=T + "ALL-C-COG-I2/3")
ask("radiotherapy-white-cells", "Radiotherapy", "BFM high risk T-cell ALL in stratum E: preventive radiotherapy and the white cell count",
    "The pages follow the treatment table: every child of 2 years or older with CNS 1 or 2 gets 1200 cGy. The guideline's chapter on radiotherapy says that BFM patients in stratum E with fewer than 100,000 white cells at diagnosis do not get it.",
    "Does the limit of 100,000 white cells also count for high risk?", "Non-high risk T-cell ALL in stratum E has the limit in its table already. CNS 3 is not affected.",
    [("No, high risk children all get it, as in the table", "Nothing changes on the pages. Page 109 should say 'non-high risk'."), ("Yes, the limit counts for them too", "High risk children with fewer than 100,000 white cells are not irradiated. The table needs the condition.")],
    None, "Page 109 names all BFM patients in stratum E; the table on page 198 has no limit. They do not agree, so we suggest nothing.", "Strata C and D have no such limit.",
    "Plan ALL-E-BFM-T2, a 7-year-old with CNS 1 and 40,000 white cells: by the table 1200 cGy, by page 109 none.", "Interim maintenance (cycle 1) of ALL-E-BFM-T2.", True, sure=False, to=T + "ALL-E-BFM-T2", linked=["radiotherapy"])
ask("infant-dexamethasone", "Infants", "Infants: dexamethasone before blinatumomab",
    "Before each block of blinatumomab the guideline gives one dose of dexamethasone, 5 mg/m². It prints no dose for infants. The pages show the printed dose and calculate nothing.",
    "How should this single dose be calculated under 12 months of age?", "Blinatumomab itself goes by body surface area for infants too.",
    [("By body surface area, 5 mg/m²", "The pages calculate it by body surface area."), ("By weight, 0.17 mg/kg", "The pages calculate it by weight. The guideline gets the dose.")],
    None, "Page 127 says that all drugs by vein or mouth are changed to weight for infants, except asparaginase, blinatumomab and imatinib. The table does not do it here, so we suggest nothing.", "Your drug list has a code for 0.17 mg/kg.",
    "An infant of 7 months, 68 cm and 8 kg (0.39 m²): 2 mg by body surface area, 1.4 mg by weight.", "BLIN courses of the infant plans; pages 153, 158, 201 and 209.", sure=False, to=T + "ALL-C-COG-I5/3", linked=["infant-no-dose"])

ask("infant-t-risk", "Infants", "Infants with T-cell ALL on the BFM plans: is non-high risk possible?",
    "The decision tree offers infants with T-cell ALL a non-high risk plan, as your plan list does, and the guideline prints infant doses for it. But its Table 24 says that every infant with T-cell ALL is high risk.",
    "Can an infant with T-cell ALL be treated on the BFM non-high risk plan?", "B-cell ALL has a clear rule: intermediate risk only if KMT2A-g is known.",
    [("No, every infant is high risk", "The 6 plans are marked as not to be used, and the guideline tables lose their infant doses."), ("Yes, under some conditions", "The tree and Table 24 get these conditions.", "Which conditions")],
    None, "Table 24 (page 97) and the treatment tables (pages 185, 189, 195, 221, 226 and 231) do not agree, so we suggest nothing.", "Pages 123 to 126 speak of high risk for infants in general, and name the exception for KMT2A-g.",
    "A 6-month-old with T-cell ALL, a good response to prednisone and a remission after induction, in stratum D.", "Plans ALL-C, D and E-BFM-IT1 and IT3.", True, sure=False, to=T + "ALL-D-BFM-IT1")

def change(id, **new):
    q = next(q for q in Q if q["id"] == id)
    if "options" in new:
        new["options"] = [{"text": o[0], "changes": o[1], **({"note": o[2]} if len(o) > 2 else {})} for o in new["options"]]
    q.update(new)



# A first answer could be read in more than one way: asked again, more narrowly
change("counts", followup=True,
       ask="Which counts should a child reach before the next course starts? If some or all courses should start whatever the counts are, please say which.",
       options=[("ANC 750 and platelets 75,000, as in the guideline", "The pages stay as they are. The course list is corrected."),
                ("Every course after induction starts whatever the counts are", "The count rule comes off all these courses. The guideline needs a correction.", "Say why, or give the source"),
                ("Only some courses start whatever the counts are", "The count rule comes off those courses only; the others keep ANC 750 and platelets 75,000.", "Which courses"),
                ("ANC 1,000 and platelets 100,000", "Courses start later on the pages, and the guideline text needs a correction.", "Say where this comes from")])
change("nelarabine", followup=True,
       ask="When nelarabine is not available, what should happen to the days of the other drugs?",
       options=[("Keep the page as now: nelarabine crossed out, and the treating doctor sets the days", "The page keeps the guideline's '7 days earlier', although its timing table means 21 days. The guideline should settle this."),
                ("Print the new days on the page", "The days must then be written out.", "Give the days, or say who will write them"),
                ("Use the stratum C course instead", "These children get one part of cyclophosphamide and cytarabine in consolidation instead of two. The guideline needs a sentence that says so.")])
change("radiotherapy", followup=True, type="multi",
       now="For B-cell ALL on the COG plans in strata C, D and E, the treatment plans show cranial radiotherapy only for high risk with CNS 3, in maintenance. The Radiotherapy page also gives the guideline's option of 12 to 18 Gy where too few intrathecal treatments can be given (page 108). Your cards for many of these plans give it to every child of 2 years or older, during consolidation.",
       ask="Which children with B-cell ALL on the COG plans in strata C, D and E should get cranial radiotherapy? Always only from the age of 2 years. Tick all that apply, but only one of the two optional choices.",
       options=[("High risk with CNS 3, strata C, D and E: 1800 cGy in maintenance", "This is what the pages show now. The cards of the course list are corrected."),
                ("The optional 12 to 18 Gy, where too few intrathecal treatments can be given: stratum C only", "The guideline says this option is 'primarily applying to stratum C'. Limiting it to C needs a change of its words."),
                ("The same option in strata C, D and E", "The option is written on the plans of all three strata, as page 108 allows."),
                ("Routine radiotherapy for more children", "More children are irradiated, and the guideline needs a correction.", "Say who, when and how much")],
       recommended=[0, 2],
       why="CNS 3: page 106. The option where intrathecal treatments are missed: page 108, for patients outside strata A and B, 'primarily applying to stratum C'. No patient with B-cell ALL gets preventive cranial radiotherapy (page 109).",
       more="'Optional' means that the site decides. It is not the routine radiotherapy of strata A and B, which does not change.",
       detail=next(q for q in Q if q["id"] == "radiotherapy")["detail"].replace("see the next question", "see question 5 (already answered)"))
change("down-cns3", followup=True,
       now="On the COG plans, every child with Down syndrome gets intrathecal methotrexate on days 8 and 29 of induction. For CNS 3 disease the guideline adds doses on days 15 and 22, or cytarabine twice weekly for children who cannot get radiotherapy. The pages show this. The BFM plans have other days: 15 and 33 for every child, plus days 8 and 22 for CNS 3.",
       ask="On the COG plans, which extra intrathecal doses should a child with Down syndrome and CNS 3 disease get in induction?",
       options=[("Days 15 and 22, or cytarabine twice weekly, as in the guideline", "The pages stay as they are."),
                ("Days 8 and 22 belong to the BFM plans only; the COG plans stay as in the guideline", "Nothing changes on the pages."),
                ("Days 8 and 22 on the COG plans too", "Day 8 already has a dose for every child, so please say what changes on day 8. The guideline needs a correction.", "Say what is given on day 8"),
                ("No extra doses", "These children get fewer intrathecal doses in induction. The guideline needs a correction.", "Say why")])
change("it-age-one", followup=True,
       ask="From which age does a child move from 6 mg of intrathecal methotrexate to 8 mg? Your answer holds for cytarabine and triple therapy too; if one differs, say so in a comment.",
       options=[("From the first birthday (12 months): 8 mg, as in the guideline", "The drug file of the website is corrected."),
                ("After 12 months: a child of exactly 12 months still gets 6 mg", "The age bands of the guideline and the pages are changed."),
                ("From the second birthday: every 1-year-old gets 6 mg", "Children of 12 to 23 months get less than the guideline gives. The guideline is corrected.", "Say where this comes from")])
change("small-children", followup=True,
       ask="For a child of 12 months or older and under 0.6 m², which dose applies? Infants under 12 months are not part of this question.",
       options=[("Calculated by body surface area", "Leukemia needs its own lines in the drug files."),
                ("The fixed doses of the website", "Small children get lower doses than the guideline prints."),
                ("By weight, for each kilogram", "The guideline changes to body surface area at 12 months, so it needs a correction.", "Say up to which age or size")])
change("resources", followup=True,
       ask="Antibiotics, antifungals and intensive supportive care have no entry. How should ARIA know whether a hospital has them? Platelets, ultrasound, CT and transplantation are already covered.",
       options=[("Add three new entries to the resource list", "Hospitals must answer three more questions."),
                ("Use entries that ARIA already has", "No new questions, if they really mean the same.", "Name the entry for each of the three")])
change("down-day-29", followup=True,
       ask="Should this one group keep the day 29 dose? These are COG standard risk plans; the schedule 'every 6 weeks' belongs to BFM plans.",
       options=[("No, take it out", "These children get 4 intrathecal doses less, like the same children in strata C and D. The guideline is corrected."),
                ("Yes, keep day 29 in the first 4 maintenance cycles", "Nothing changes on the pages.", "Why does only stratum E have it"),
                ("Another schedule", "These children get the schedule you give.", "Which schedule")])

# What the team's spreadsheet copy of the regimen tables (ALL RISK TABLES) shows. It decides nothing; the guideline is version 1.4
for qid, seen in (("down-day29", "has day 29 for high risk B-cell ALL with Down syndrome (all strata) and for T-cell ALL in strata A to C, but not for T-cell ALL in strata D and E"),
                  ("mtx-day57", "has no day 57 either"),
                  ("under-ten", "prints the same induction under 10 years for the plans with and without blinatumomab"),
                  ("hdmtx-counts", "says white cells (WBC) in several of these courses, where version 1.4 says neutrophils (ANC)"),
                  ("down-day-29", "has no day 29 dose in this maintenance table")):
    change(qid, more=f"{next(q for q in Q if q['id'] == qid)['more']} The team's spreadsheet copy of the regimen tables {seen}.")

# All 29 were answered and applied to the pages on 25 December 2026: folded away on the form, with their numbers
for q in Q:
    q["settled"] = "25 December 2026"
    q.pop("followup", None)

ask("radiotherapy-repeat", "Radiotherapy", "BFM high risk, strata D and E: radiotherapy listed again in the second interim maintenance",
    "The first and the second interim maintenance are the same course on the pages, so cranial radiotherapy is listed in both, each time 'between Days 8-22 of cycle 1'. The pages add an 'Under review' note on the second.",
    "Is cranial radiotherapy given only in the first interim maintenance?", "Who gets radiotherapy, and the dose, do not change.",
    [("Yes, only in the first interim maintenance", "On the second it is crossed out."), ("No", "Please say when and how much is given.", "Say what")],
    0, "Guideline page 106: cranial radiotherapy is given at the start of maintenance, which for BFM high risk is interim maintenance #1, and the treatment tables say 'cycle 1'.",
    "A child who is not yet 2 years old then may get it in the first maintenance cycle instead, as the guideline says.",
    "Plan ALL-D-BFM-B2, a 6-year-old with CNS 3: interim maintenance is course 8 and again course 11.",
    "ALL-D and E-BFM-B2, B5, T2, I2, I5 and IT2.", sure=False, to=T + "ALL-D-BFM-B2/11", linked=["radiotherapy"])

ask("it-without-radiotherapy", "Radiotherapy", "BFM stratum E high risk T-cell ALL: spinal treatment in maintenance without radiotherapy",
    "Since question 27, children of 2 years or older with CNS 1 or 2 and fewer than 100,000 white cells get no cranial radiotherapy. Maintenance gives intrathecal methotrexate every 6 weeks 'for patients who did not receive cRT (age ≤2 years) only'. The pages show those words and add an 'Under review' note.",
    "Should these older children get the 6 doses of intrathecal methotrexate in maintenance?", "Who gets radiotherapy does not change.",
    [("Yes, they get it, as in non-high risk of stratum E", "The condition on the pages is extended to them."), ("No", "These children get neither radiotherapy nor intrathecal methotrexate in maintenance.", "Why")],
    0, "The treatment table (page 198) names only children aged 2 or under. The non-high risk table of the same stratum gives the doses to older children with fewer than 100,000 white cells as well.",
    "Read literally, an older child could get neither treatment in this phase.",
    "A 5-year-old with CNS 1 and 40,000 white cells on plan ALL-E-BFM-T2.", "Maintenance of ALL-E-BFM-T2 and ALL-E-BFM-IT2.", sure=False, to=T + "ALL-E-BFM-T2/14", linked=["radiotherapy-white-cells"])

FORM = {
    "words": [
        {"term": "Guideline", "meaning": "The ARIA guideline for acute lymphoblastic leukemia, version 1.4, file of 16 December 2026. Page numbers are those of the PDF."},
        {"term": "Course list", "meaning": "The team's Excel workbook with plans, cards and courses, which people have checked: version 2 of 24 December 2026."},
        {"term": "The pages", "meaning": "This test version of the leukemia section."},
        {"term": "Stratum", "meaning": "A level of hospital resources, from A (basic) to E (most complete). It is not a risk group of the patient."},
        {"term": "COG, BFM", "meaning": "The two families of treatment that the guideline uses: Children's Oncology Group and Berlin-Frankfurt-Münster."},
        {"term": "CNS 3", "meaning": "Clear signs of leukemia in the central nervous system (CNS), the brain or spinal fluid, at diagnosis."},
        {"term": "IM #1, IM #2", "meaning": "First and second interim maintenance, the courses before and after delayed intensification."}],
    "decided": [
        {"what": "Until these questions are answered, the pages show the guideline's version. Where the answer could change a treatment on a page, a note 'Under review' stands there.", "why": "Decided by Nickhill Bhakta, 24 December 2026.", "covers": []},
        {"what": "Plan IDs, branches of the decision tree and survival groups come from the course list.", "why": "All survival groups were compared with Appendix X of version 1.4 (pages 589 to 592) and are the same.", "covers": []}],
    "items": Q,
    "information": [
        {"area": "Course list and guideline", "text": "All 160 plans were compared, in both directions. Apart from the points asked here, drugs, doses and days are the same.", "covers": []},
        {"area": "Guideline corrections that follow from the answers", "text": "Page numbers as above. Nelarabine not available: the text says 7 days earlier, the timing table means 21 (question 2). Infant cytarabine on pages 194 and 195 lacks 2.5 mg/kg (10). Infant mercaptopurine: 0.8 mg/kg everywhere (11). Counts after Protocol III: 750 and 75,000 (19). Maintenance in favorable high risk starts on day 64 (20). Down syndrome T-cell: 'Day 43' for part 2 (21). Table 40, page 274, against the treatment tables (22). Page 179: the day 29 dose goes (25). Calcium folinate and dexamethasone before blinatumomab for infants (26, 28). Page 198: the white cell limit (27). Infant doses of the non-high risk T-cell plans go (29).", "covers": []},
        {"area": "Slips in the guideline itself", "text": "Page 210, BFM high risk T-cell ALL, block HR2: methotrexate 5000 mg/m² is printed without calcium folinate. Page 192 has it. No plan of the pages uses this row, but somebody who reads the PDF could miss the rescue. Please correct this one first.", "covers": []},
        {"area": "Slips in the guideline itself", "text": "Page 235, Philadelphia-positive ALL in stratum A: 'CN3 only' should read 'CNS 3 only'. The same slip is in the comment of course CC-IM1-013 of your list. It matters: pegaspargase on days 2 and 22 is meant for these children only.", "covers": []},
        {"area": "Slips in the guideline itself", "text": "Page 238: 'Maintenance - Day 57 Interim Maintenance #' lacks the number 2.", "covers": []},
        {"area": "Slips in the guideline itself", "text": "Pages 192 and 210: intrathecal methotrexate for patients without radiotherapy is said to be for age 2 or under, radiotherapy for age 2 or over. A child of exactly 2 is in both; probably 'under 2' is meant.", "covers": []},
        {"area": "Slips in the guideline itself", "text": "Page 177: 'every 6 hours x to be given' lacks the number 2. Page 170: '75k/µ' lacks the L.", "covers": []},
        {"area": "Slips in the guideline itself", "text": "Page 243, delayed intensification for Philadelphia-positive ALL: 'VCR mg/m2 1.5' should read 1.5 mg/m². Your course list has it right.", "covers": []},
        {"area": "Slips in the guideline itself", "text": "Page 84, testicular biopsy: 'internal spasmatic fascia' is probably 'spermatic'.", "covers": []}],
}
if __name__ == "__main__":
    assert sum(q["matters"] for q in Q if not q.get("settled")) <= 12
    (ROOT / "src/host/review-form.json").write_text(json.dumps(FORM, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(Q), "questions,", sum(q["matters"] for q in Q), "that matter most")
