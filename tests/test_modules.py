"""Tests for the shared modules. Every repo that carries a module carries this file too: a missing module is skipped, and said."""
import contextlib
import importlib.util
import io
import pathlib
import tempfile
import zipfile

HERE = pathlib.Path(__file__).resolve().parent
PLACES = [HERE.parent / "modules" / "scripts", *HERE.parent.glob("skills/*/scripts")]


CHECK_DRAFT = "1a764861f62b13f50474d75cd5937e8b15a6ef10545671b1a5dd5aa63b5bcaa2"  # sha256 of the shared check_draft.py


def load(name):
    for p in PLACES:
        if (p / f"{name}.py").is_file():
            spec = importlib.util.spec_from_file_location(name, p / f"{name}.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    print(f"skipped: {name}.py is not in this repo")
    return None


def run(mod, files, *args):
    """Exit code and everything printed. Names in args that are files get their folder."""
    with tempfile.TemporaryDirectory() as d:
        for n, c in files.items():
            (pathlib.Path(d) / n).write_bytes(c if isinstance(c, bytes) else c.encode())
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = mod.main([str(pathlib.Path(d) / a) if a in files or a.startswith("gone") else a for a in args])
        return code, out.getvalue()


def test_sums_and_dates():
    m = load("work_out")
    if not m:
        return
    for ask, want in {
        "30 * 6 / 30": "= 6", "1240 * 19%": "= 235.60", "10 / 3": "= 3.33 (rounded)", "-(2 + 3) * 2": "= -10", "0.125 * 1": "= 0.13 (rounded)",
        "2026-01-31 + 1 month": "= 2026-02-28 (Saturday)", "2028-01-31 + 1 month": "= 2028-02-29",
        "2027-03-31 " "- 60 days": "= 2027-01-30",
        "2026-12-31 + 3 business days": "= 2027-01-05", "2024-02-29 + 1 year": "= 2025-02-28", "2026-01-03 to 2026-02-14": "= 42 days",
        "2026-02-14 to 2026-01-03": "= -42 days",
        "2026-02-14 " "- 2026-01-03": "= 42 days",
        "2026-12-30T23:55 + 72 hours": "= 2027-01-02, 23:55 (Saturday)", "2026-12-09T06:00 to 2026-12-17T18:00": "= 204 hours = 8.50 days",
        "2026-12-30T23:55 + 1 month": "= 2027-01-30, 23:55",
    }.items():
        assert want in m.work_out(ask), (ask, m.work_out(ask))


def test_sums_refuse():
    m = load("work_out")
    if not m:
        return
    for bad in ("1,240 + 3", "3 / 0", "2 +", "2 3", "(2", "__import__('os')", "2026-02-30 + 1 day", "2026-01-01 + 3 hours", "2026-01-01T09:00 to 2026-01-02", "2026-01-01 - 3", "9999-12-31 + 1 day"):
        code, out = run(m, {}, bad)
        assert code == 2 and "NOT WORKED OUT" in out, (bad, out)


def test_log_only_good_lines():
    m = load("work_out")
    if not m:
        return
    with tempfile.TemporaryDirectory() as d:
        log = pathlib.Path(d) / "work.txt"
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            assert m.main(["2 + 2", "3 / 0", "--log", str(log)]) == 2
        assert log.read_text() == "2 + 2 = 4\n"


CSV = 'Payments report\n\nid;date;customer;amount;plan\n1;03/04/2026;Shop A;"1.234,50 €";Pro\n2;05/04/2026;Shop B;"49,00 €";Basic\n3;06/04/2026;Shop B;n/a;Basic\n4;06/04/2026;Shop C;"(49,00) €";Basic\n'


def test_messy_export():
    m = load("read_file")
    if not m:
        return
    code, out = run(m, {"a.csv": CSV}, "a.csv", "--sum", "amount", "--by", "customer")
    assert code == 1
    for want in ("4 rows, 5 columns", "sum 1234.50", "NOT in the sum: n/a", "day or month first cannot be told", "Shop A: 1234.50 (1 rows)", "Payments report"):
        assert want in out, (want, out)


def test_numbers_two_ways():
    m = load("read_file")
    if not m:
        return
    for text, want in {"1,234.50": "1234.50", "1.234,50": "1234.50", "EUR 12": "12", "-$5.5": "-5.5", "(49,00) €": "-49.00", "1,234": "1234", "12,5": "12.5", "1.234.567": "1234567"}.items():
        assert str(m.number(text)) == want, (text, m.number(text))
    assert m.number("n/a") is None and m.number("3 of 4") is None


def test_unread_is_not_ok():
    m = load("read_file")
    if not m:
        return
    for files, name in (({"a.pdf": "x"}, "a.pdf"), ({"a.csv": ""}, "a.csv"), ({"a.csv": "one,two\n"}, "a.csv"), ({}, "gone.txt"), ({"a.docx": "no zip"}, "a.docx")):
        code, out = run(m, files, name)
        assert code == 2 and "NOT READ" in out, (name, out)


def test_mail_page_and_two_currencies():
    m = load("read_file")
    if not m:
        return
    mail = "From: a\nSubject: Hello\nContent-Type: text/html\n\n<p>Line one</p><script>bad()</script><p>Line &amp; two</p>"
    code, out = run(m, {"m.eml": mail, "p.html": "<html><style>x</style><p>Price 9</p>", "c.csv": "a,amount\n1,$5\n2,€6\n"}, "m.eml", "p.html", "c.csv")
    assert "Subject: Hello" in out and "Line & two" in out and "bad()" not in out and "Price 9" in out and "more than one currency" in out, out
    assert code == 1


def test_word_file_with_tracked_changes():
    m = load("read_file")
    if not m:
        return
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("word/document.xml", f"<w:document {ns}><w:body><w:p><w:r><w:t>Cap is </w:t></w:r><w:ins><w:r><w:t>unlimited</w:t></w:r></w:ins><w:del><w:r><w:delText>12 months</w:delText></w:r></w:del></w:p></w:body></w:document>")
    code, out = run(m, {"c.docx": b.getvalue()}, "c.docx")
    assert code == 1 and "Cap is unlimited" in out and "1 added" in out and "12 months" not in out, out


MAIL = "I paid 30 EUR on 3 March 2026 and it was broken for six days. You may quote me: \"The rain killed the season, not the price.\"\nTallkerto costs 19 EUR a month. Sent to 212 customers, answered by 31 shops.\nWrite to help\x40tallkerto.example. Pay within 30 days. Greetings, Marta Oduya\n"
SHEET = "id,kind,status,sum\n1,butcher,paying,190.50\n2,butcher,paying,20\n3,cafe,stopped,7\n4,butcher,stopped,1\n"


def draft(text, work="", *more, **files):
    m = load("check_draft")
    if not m:
        return None
    all_ = {"d.md": text, "mail.txt": MAIL, "list.csv": SHEET, **({"work.txt": work} if work else {}), **{k.replace("_", "."): v for k, v in files.items()}}
    return run(m, all_, *all_, *more)


def expect(code, wants, got):
    if got is None:
        return
    assert got[0] == code, got[1]
    for w in wants:
        assert w in got[1], (w, got[1])


def test_a_true_draft_passes():
    expect(0, ["No FIX against 2 files. Show it."], draft("Marta, Tallkerto is 19 EUR a month, 228 EUR a year. You paid 30 EUR on Tuesday 3 March 2026, so it was due by 2 April.\n"
           "\"The rain killed the season, not the price.\" 2 of 3 butchers pay, 210.50 together. 31 of 212 customers answered. Mail help\x40tallkerto.example.\n"
           "| what | EUR |\n|---|---|\n| one | 19.00 |\n| two | 30.00 |\n| three | 20.00 |\n| **all** | **69.00** |\n\nSo 69 EUR it is."))


def test_a_name_written_wrong():
    expect(1, ['line 1, 2: the name "Tallkeroto": did you mean Tallkerto?', "1 FIX"], draft("# Tallkeroto\nBuy Tallkeroto today."))
    expect(1, ['the name "Brandvold" is in no file'], draft("Thank you, Dr. Brandvold."))
    expect(0, ["No FIX"], draft("Designed for butchers. Changed today. Could you pay? In Austria too."))


def test_a_long_number_with_a_slip():
    expect(1, ['the number "21,943.50": the files have 21,493.50 (bill.txt: Total 21,493.50'], draft("You pay 21,943.50 EUR.", bill_txt="Total 21,493.50 EUR"))
    expect(1, ['the files have 104275'], draft("Order 104276 is late.", bill_txt="order 104275"))


def test_what_is_in_no_file_is_yours_and_no_alarm():
    expect(0, ["No FIX", "YOURS, in none of their files: 17 June, 4,400"], draft("You get 4,400 EUR. Pay by 17 June."))
    expect(0, ["No FIX"], draft("3,800 is left.", bill_txt="open 3,600 and 6,800"))  # a sum, not a slip of 3,600


def test_dates_and_weekdays():
    expect(1, ["3 March 2026 is a Tuesday in 2026, not a Monday"], draft("On Monday 3 March 2026 you paid."))
    expect(0, ["No FIX"], draft("Pay by Wednesday 17 June."))
    expect(1, ["there is no 31 November"], draft("Pay by 31 November."))
    year = dict(note_txt="Today is Monday 9 November. Dispute 55-2087.")  # no year in the files: the weekday tells it
    m = load("check_draft")
    if m:
        for text, code in (("Pay by Friday 4 December.", 0), ("Pay by 4 December.", 0), ("Pay by Monday 4 December.", 1), ("| Thu 19 | load 3 |", 0)):
            got = run(m, {"d.md": text, "note.txt": year["note_txt"]}, "d.md", "note.txt")
            assert got[0] == code, (text, got[1])


def test_a_sum_with_a_scale_or_as_the_end_of_a_longer_one():
    expect(0, ["No FIX"], draft("540,000 x 188 x 0.92 x 19% = 17.7 million, and 6 x \u20ac11 x 12 = \u20ac792"))
    expect(1, ["19 x 31 = 589 is wrong"], draft("19 x 31 = 589 million"))


def test_a_better_sentence_is_no_wrong_quote():
    table = '| Old | New sentence |\n|---|---|\n| a | "Tallkerto has cost 19 EUR a month." |'
    expect(0, ["No FIX"], draft(table))
    expect(1, ["not word for word"], draft('Put this on the page now: "The rain has killed the season, not the prices."'))  # her words, not ours
    expect(0, ["No FIX"], draft('The page says "sent by the fourth of December". Text: "sent by the fourth of December"'))
    expect(0, ["No FIX"], draft('Ask before anyone says "we never train on your data".'))
    expect(1, ["nobody says this in the files"], draft(table.replace('| "Tall', '| Marta said "Tall')))


def test_names_of_a_country_and_two_ways_to_write_one():
    files = dict(note_txt="Oats from Canada for the Baeckerei Kornfeld")
    expect(0, ["No FIX"], draft("The Canadian oats go to the B\u00e4ckerei Kornfeld.", **files))
    expect(1, ["did you mean Kornfeld?"], draft("The oats go to Kronfeld.", **files))


def test_quotes_and_addresses():
    expect(1, ["not word for word", "The rain killed the season, not the price"], draft('"The rain has killed the season, not the prices."'))
    expect(1, ["nobody says this in the files"], draft('Marta said "we will double our orders next year".'))
    expect(0, ["No FIX"], draft('Put this on the page: "Fresh bread every morning, at your door."'))
    expect(1, ['did you mean "help\x40tallkerto.example"?'], draft("Write to hello\x40tallkerto.example."))


def test_work_txt_is_there_for_who_wants_it():
    text = "My price for you is 47 EUR. Together that is 589 EUR."
    expect(0, ["YOURS, in none of their files: 47, 589"], draft(text))
    expect(0, ["YOURS, from work.txt: 47, the price I propose"], draft(text, "mine: 47, the price I propose\n19 * 31 = 589\n"))
    expect(1, ["19 * 31 = 590 is wrong"], draft(text, "mine: 47, my price\n19 * 31 = 590\n"))
    expect(0, ["38 * 15.5 = 589 starts from 38"], draft(text, "mine: 47, my price\n38 * 15.5 = 589\n"))
    expect(1, ["the sum 19 x 3 = 58 is wrong"], draft("19 x 3 = 58"))


def test_nothing_read_is_not_ok():
    m = load("check_draft")
    if not m:
        return
    for files, args in (({"d.md": "", "a.txt": MAIL}, ("d.md", "a.txt")), ({"d.md": "Hello", "a.txt": " "}, ("d.md", "a.txt")), ({"d.md": "Hello"}, ("d.md", "gone.txt")),
                        ({"d.md": "Hello", "a.pdf": "%PDF-1.7"}, ("d.md", "a.pdf")), ({"d.md": "Hello", "work.txt": "mine: 5"}, ("d.md", "work.txt"))):
        code, out = run(m, files, *args)
        assert code == 2 and "NOTHING CHECKED" in out, out
    code, out = run(m, {"d.md": "Hello 45 EUR", "a.txt": MAIL + "45", "b.pdf": "%PDF-1.7"}, "d.md", "a.txt", "b.pdf")
    assert code == 1 and "1 could not be read" in out and "Show it" not in out, out


def test_the_draft_is_no_source_for_itself():
    m = load("check_draft")
    if not m:
        return
    with tempfile.TemporaryDirectory() as d:
        (pathlib.Path(d) / "mail.txt").write_text(MAIL)
        (pathlib.Path(d) / "draft.md").write_text("You get 4,400 EUR.")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert m.main([d + "/draft.md", d]) == 0
        assert "YOURS, in none of their files: 4,400." in out.getvalue()


def test_a_folder_gives_only_texts_that_belong_to_it():
    m = load("check_draft")
    if not m:
        return
    with tempfile.TemporaryDirectory() as d:
        root, away = pathlib.Path(d, "job"), pathlib.Path(d, "away")
        for name in ("job/mail.txt", "job/sub/more.MD", "job/list.csv", "job/page.html", "job/m.eml", "job/x.json", "job/.env", "job/.git/config.txt", "job/sub/.keys/k.txt", "job/.hidden.txt",
                     "job/id_rsa", "job/key.pem", "job/run.py", "job/scan.pdf", "away/secret.txt", "job/bad\x1b[2J\nname.txt"):
            pathlib.Path(d, name).parent.mkdir(parents=True, exist_ok=True)
            pathlib.Path(d, name).write_text("Kestrelmoor pays 7,341 EUR." if name.startswith("away") or "/." in name or name.endswith(("rsa", "pem", "py")) else MAIL)
        (root / "link.txt").symlink_to(away / "secret.txt")
        (root / "inside.txt").symlink_to(root / ".env")
        (root / "folder").symlink_to(away)
        (root / "round.txt").symlink_to(root / "round.txt")
        (root / "draft.md").write_text("You get 7,341 EUR.")
        opened, read = [], m.read
        m.read = lambda p: opened.append(pathlib.Path(p).name) or read(p)
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = m.main([str(root / "draft.md"), str(root)])
        finally:
            m.read = read
        out = out.getvalue()
        assert set(opened) == {"draft.md", "mail.txt", "more.MD", "list.csv", "page.html", "m.eml", "x.json", "bad\x1b[2J\nname.txt"}, opened
        said = next(x for x in out.splitlines() if x.startswith("READ  "))
        assert all(n in said for n in ("mail.txt", "sub/more.MD", "list.csv", "page.html", "m.eml", "x.json")) and "draft" not in said and "link" not in said and "\x1b" not in out, out
        left = next(x for x in out.splitlines() if x.startswith("NOT READ"))
        assert all(n in left for n in ("scan.pdf", "id_rsa", "key.pem", "run.py", "link.txt", "inside.txt")) and ".env" not in out and ".hidden" not in out and "secret" not in out, out
        assert code == 1 and "YOURS, in none of their files: 7,341" in out and "could not be read" in out and "Show it" not in out, out
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            m.main([str(root / "draft.md"), str(root / "run.py")])  # a file that somebody names is read
        assert "READ  " in out.getvalue() and "run.py" in out.getvalue() and "7,341" not in out.getvalue(), out.getvalue()


LIMITS = "Shop form: describe what you sell, max 20 words.\nThe sign on the door: one line, 40 characters at most.\n"
LONG = "We mend chairs, tables and shelves in the old mill by the river and bring them back to you on the same day, every week but one."  # 27 words, 127 characters by wc


def test_a_limit_in_the_label_is_counted():
    expect(1, ['line 1: "Text for the flyer" is 27 words, its label says about 15'], draft(f"**Text for the flyer (about 15 words):**\n\n{LONG}\n"))
    expect(1, ["is 27 words, its label says at most 25"], draft(f"## Flyer, max 25 words\n> {LONG}\n\nThis is a note to you and does not count."))
    expect(1, ["is 27 words, its label says at most 20"], draft(f"**Flyer (27 words, limit 20)**\n```\n{LONG}\n```\n"))
    expect(1, ["is 127 characters, its label says at most 100"], draft(f"**About line** (under 100 characters): {LONG}"))
    expect(1, ["is 27 words, its label says 12"], draft(f"| What | Words |\n|---|---|\n| Sign (12 words) | {LONG} |"))
    expect(1, ["is 27 words, its label says at least 40"], draft(f"**Flyer (at least 40 words):**\n{LONG}"))
    expect(1, ["about half a page"], draft("**The mail to Marta (half a page)**\n\n" + "\n\n".join([LONG] * 14)))
    for good in (f"**Flyer (27 words):**\n{LONG}", f"**Flyer (about 25 words):**\n{LONG}\n\n---\n\nMore words that are for you.", f"**Flyer (max 30 words):** {LONG}\n\n**Notes**\nMany more words stand here for you to read.",
                 f"**Sign (max 30 words):**\n{LONG}\n\nThe sign has no price on it, because it changes each spring."):
        expect(0, ["COUNTED", "27 words", "No FIX"], draft(good))
    expect(0, ['"Flyer": 27 words, 27 (its label)', '"Flyer": 27 words, at most 30 (its label)'], draft(f"**Flyer (27 words, max 30):**\n{LONG}"))
    expect(0, ["No FIX"], draft("**Marta's part:** her line has a hard limit of 5 words, so she cuts it herself."))


def test_a_limit_of_field_7_is_not_held_against_field_8():
    form = "Field 7. What do you do? One sentence. Max 140 characters including spaces.\n\nField 8. Text for the programme. Max 60 words.\n"
    both = f"**Field 7 (max 140 characters)**\n\nWe mend chairs.\n\n**Field 8 (max 60 words)**\n\n{LONG} {LONG}\n"
    expect(0, ['"Field 7": 15 characters, at most 140', '"Field 8": 54 words, at most 60', "No FIX"], draft(both, form_txt=form))
    expect(1, ['"Field 7" is 127 characters, form.txt says at most 100'], draft(f"**Field 7**\n\n{LONG}\n\n**Field 8**\n\nWe mend chairs.\n", form_txt=form.replace("140", "100")))
    expect(1, ["is 27 words, note.txt says at most 20"], draft(f"**Flyer 80 words**\n\n{LONG}\n", note_txt="The flyer: max 20 words.\n"))


def test_a_limit_in_their_files_is_counted():
    expect(1, ['"Shop form" is 27 words, mail2.txt says at most 20'], draft(f"**Shop form:**\n{LONG}", mail2_txt=LIMITS))
    expect(1, ['"Door sign" is 127 characters, mail2.txt says at most 40'], draft(f"**Door sign**\n{LONG}", mail2_txt=LIMITS))
    expect(0, ['"Door sign": 14 characters, at most 40 (mail2.txt)', "No FIX"], draft("**Door sign**\nWe mend chairs", mail2_txt=LIMITS))
    expect(0, ['LIMIT nobody counted: "at most 20 words" (mail2.txt', "No FIX"], draft("**Text**\nWe mend chairs", mail2_txt=LIMITS))
    expect(1, ['"Leaflet" is 27 words, mail2.txt says about 15'], draft(f"**Postcard**\nWe mend chairs\n\n**Leaflet**\n{LONG}", mail2_txt="for the postcard a line (8 words max, it is small) and something like 15 words for the leaflet"))
    for part in ("**What changed in the form and why:**", "**Before you send the shop form to the printer tomorrow:**"):  # advice, not the text
        expect(0, ["No FIX"], draft(f"{part}\n{LONG}", mail2_txt=LIMITS))
    expect(0, ["No FIX"], draft(f"**Flyer (max 30 words):**\n{LONG}", mail2_txt="a flyer, about 20 words"))  # one real limit is enough
    expect(0, ["No FIX"], draft(f"**Flyer (22 words):**\n{LONG}", mail2_txt="a flyer, about 25 words"))
    got = draft(f"**Flyer (about 15 words):**\n{LONG}", mail2_txt="a flyer, about 12 words")
    assert got is None or got[1].count("FIX  ") == 1 and "mail2.txt says about 12" in got[1], got[1]  # one text, one line
    expect(0, ["No FIX"], draft(f"**Shop form:**\n{LONG}", mail2_txt="The shop form came back. In other words: the manual has 12,000 words. She said 3 words to me."))


def test_a_wrong_weekday_is_not_saved_by_the_year_after():
    files = dict(note_txt="Invoice of 2027-05-20, due 2027-06-30. Today is 12 June 2027.")
    expect(1, ["16 June is a Wednesday, not a Friday"], draft("Please pay by Friday 16 June.", **{"list_csv": "a,b\n1,2\n", "mail_txt": files["note_txt"]}))
    expect(0, ["No FIX"], draft("See you on Tuesday 4 January.", mail_txt="Today is 20 December 2027."))


def test_the_check_program_is_the_one_from_the_engine():
    """One file, the same in all agents. Change it in the engine, then CHECK_DRAFT here, then copy both everywhere."""
    import hashlib
    for p in PLACES:
        if (p / "check_draft.py").is_file():
            assert hashlib.sha256((p / "check_draft.py").read_bytes()).hexdigest() == CHECK_DRAFT, f"{p}/check_draft.py is not the shared one"


def test_shared_parts_were_not_edited_here():
    """The lock file says what each shared part looked like when it was copied. Change a part in the engine, never in a repo."""
    import hashlib
    import json
    import re
    lock, skills = HERE.parent / ".github" / "engine.json", list(HERE.parent.glob("skills/*/SKILL.md"))
    if not lock.is_file():
        assert not skills, ".github/engine.json is missing"
        return
    where = {"crew": "references/crew.md", "read_file": "scripts/read_file.py", "work_out": "scripts/work_out.py", "check_draft": "scripts/check_draft.py"}
    parts = json.loads(lock.read_text())["parts"]
    assert parts
    for name, p in parts.items():
        if name == "check_draft":  # held against CHECK_DRAFT above, the one place for its sum
            continue
        if name == "method":
            text = re.search(r"^## How you work\n.*?(?=^## )", skills[0].read_text(), re.M | re.S)[0]
        else:
            text = (skills[0].parent / where[name]).read_text()
        assert hashlib.sha256((text.rstrip("\n") + "\n").encode()).hexdigest() == p["sha256"], f"{name} was edited in this repo"
