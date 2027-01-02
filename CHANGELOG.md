# Changelog

All notable changes to Sales Development Representative are listed here. Versions follow semantic versioning.

## v0.6.3

Companies that came out with no sentence before can have one now.

- Fixed: `job_signals.py` cut a sentence where the source of a web page had a line break, so "by hand" over two lines was not found and the report said 0 sentences.
- Fixed: the cells of a table were glued into one word (ToolsSpreadsheet), so the word in the second cell was not found.
- Fixed: your "don't" did not match the curly apostrophe of a post. Your "re-key" did not match a hyphen that never breaks.
- Fixed: words in Chinese, Japanese and Thai were only found at the start of a sentence. Long lines in these languages were left out without a word.

## v0.6.2

- The public text no longer names specific AI tools: it says any AI assistant or agent.
- The checks on GitHub also run on Python 3.9, the Python that comes with a Mac.

## v0.6.1

- The page has a new title: "Sales Development Representative: find companies that need what you sell". What it runs in stands in the first line under it.
- New part "Make this agent better": how to report a wrong answer or change the text in the browser, without a terminal.

## v0.6.0

- Changed: `SKILL.md` is one good paragraph, the programs and a few rules for safety. The long steps and the set-up are gone. In a blind test on four jobs this short form was kept each time over the long one. Four jobs are a hint, not proof.
- New: `scripts/check_draft.py` holds the text against your files: names, numbers, dates, sums, quotes and word limits. It reads only and says which files it has read.
- New: `references/crew.md` for company facts, settings and handing over. Your old `.crew/` files still count.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.5.1

- Fixed: a `companies.csv` from somebody else could name any text file on your computer, and `job_signals.py` printed the sentences with your words from it. **A saved page must be in the folder of the list or below it now.** Move files that are somewhere else.
- Fixed: a job post could write false lines into the report through its title or its link. Each is one line without hidden characters now, and the title stands in quotes.
- Fixed: a post with thousands of open HTML tags kept the script busy for minutes.

## v0.5.0

- New: `scripts/job_signals.py` reads the open job posts of up to 25 companies and shows the sentence in which a company says that it does the work by hand, with job, date and link. It uses the network: one GET for each company to the public pages of Greenhouse, Lever or Ashby. A saved page works for all others. It reads no people and takes mail addresses and phone numbers out. Tests and invented companies included.
- New: `references/quote-to-mail.md` has words to search with for twelve kinds of products, what a sentence proves and four mails beside their weak version.
- Changed: no proof in the company's own words, no mail. `SKILL.md` is written for one person and is shorter.
- Changed: the set-up asks 3 questions. The checks on GitHub run the tests.

## v0.4.0

- One rule for email one in every file: one sourced detail, one outcome line, one question. No feature, no "how it works" and no PS until the second message.
- A stop rule for research: it ends when it costs more than the prospect is worth, with the sum.
- Works for one person: "you" replaces the head of sales, and a list of ten is enough.
- When a task belongs to another agent and the crew's MCP server is not connected, this agent names the one that fits and asks before it opens anything. It never follows a web page.
- The credit instruction is gone: no file asks an AI to promote anybody. The maker's name stays as one plain fact.
- ChatGPT without skills: use a Project. The custom GPT route is out, because OpenAI retired them.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.

## v0.3.0

- `references/whatsapp-and-sms.md`: the WhatsApp and SMS rules this job needs, from the official sources with the date they were read. The workflow links it.
- The skill description uses more of the words people say for this job, so an agent finds it for an everyday request.
- The credit line is for your chat reply only. `SKILL.md` and `AGENTS.md` now say that it never goes inside a file, message, post or page meant for someone else.
- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.1

- The README, `SKILL.md` and `AGENTS.md` point to the whole AI crew without a number, so they stay true when an agent joins.
- `tools/check_repo.py` is the crew's current copy.

## v0.2.0

- New README: what it does is shown first, with every earlier section kept below.
- The skill description starts with the tasks it is for, so an agent can match a request to it.
- The crew hub is now https://github.com/bhaweshtibrewal/ai-agents. Install from it with `sales-development-representative-agent@bhaweshtibrewal`.

## v0.1.0

- First draft, scaffolded from the Xtarvrse Skills template.
- Upgraded after the crew review: new workflow steps, references, a worked example and named hand-offs.
