"""Generate a synthetic `My Clippings.txt` for demos.

These highlights are thematic paraphrases — written to plausibly resemble what
a reader might mark in each book — NOT verbatim quotes. Use this file for
testing, screenshots, and LinkedIn demos clearly labeled as demo data. Replace
with your real `My Clippings.txt` whenever it's available.

Usage:
    python scripts/generate_demo_clippings.py
    # writes examples/clippings_demo.txt
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "examples" / "clippings_demo.txt"
SEPARATOR = "=========="

# (title, author, [(highlight_text, note_or_None), ...], anchor_date)
# anchor_date is when the reader "started" the book; highlight dates cluster around it.
LIBRARY = [
    (
        "Thinking, Fast and Slow",
        "Daniel Kahneman",
        datetime(2020, 3, 14),
        [
            ("A reliable way to make people believe in falsehoods is frequent repetition, because familiarity is not easily distinguished from truth.", None),
            ("Nothing in life is as important as you think it is while you are thinking about it.", "focusing illusion"),
            ("We are prone to overestimate how much we understand about the world and to underestimate the role of chance in events.", None),
            ("The confidence that individuals have in their beliefs depends mostly on the quality of the story they can tell about what they see, even if they see little.", None),
            ("Loss aversion is a powerful conservative force that favors minimal changes from the status quo.", None),
            ("System 1 is gullible and biased to believe, System 2 is in charge of doubting and unbelieving — but System 2 is sometimes busy, and often lazy.", None),
            ("The illusion that we understand the past fosters overconfidence in our ability to predict the future.", None),
            ("People who are cognitively busy are also more likely to make selfish choices, use sexist language, and make superficial judgments in social situations.", None),
            ("A general law of least effort applies to cognitive as well as physical exertion.", None),
            ("We can be blind to the obvious, and we are also blind to our blindness.", "the WYSIATI principle in one line"),
        ],
    ),
    (
        "The Beginning of Infinity",
        "David Deutsch",
        datetime(2020, 9, 2),
        [
            ("Problems are inevitable; problems are soluble. The two are corollaries of the same view of knowledge.", None),
            ("All evils are caused by insufficient knowledge.", None),
            ("Good explanations are hard to vary while still accounting for what they purport to account for.", "the central criterion"),
            ("Optimism is, in the first instance, a way of explaining failure, not prophesying success.", None),
            ("Bad philosophy cannot easily be countered by good philosophy — argument is not enough.", None),
            ("Knowledge can only ever advance one conjecture and refutation at a time.", None),
            ("The growth of knowledge consists of the correction of misconceptions in our theories.", None),
            ("Static societies eventually fail because their characteristic inability to create knowledge cannot withstand changing conditions indefinitely.", None),
        ],
    ),
    (
        "Sapiens: A Brief History of Humankind",
        "Yuval Noah Harari",
        datetime(2021, 1, 18),
        [
            ("Large numbers of strangers can cooperate successfully by believing in common myths.", None),
            ("Money is the most universal and most efficient system of mutual trust ever devised.", None),
            ("The Agricultural Revolution was history's biggest fraud. Wheat domesticated us, not the other way around.", "great chapter framing"),
            ("Consistency is the playground of dull minds.", None),
            ("History is something that very few people have been doing while everyone else was ploughing fields and carrying water buckets.", None),
            ("We did not domesticate wheat. It domesticated us.", None),
            ("Biology enables, culture forbids.", None),
            ("The pursuit of an easier life resulted in much hardship, and not for the last time.", None),
        ],
    ),
    (
        "Antifragile: Things That Gain from Disorder",
        "Nassim Nicholas Taleb",
        datetime(2021, 5, 22),
        [
            ("Some things benefit from shocks; they thrive and grow when exposed to volatility, randomness, disorder, and stressors.", None),
            ("The fragile wants tranquility, the antifragile grows from disorder, and the robust doesn't care too much.", None),
            ("You will never fully convince someone that he is wrong; only reality can.", None),
            ("If you have extra cash in the bank, you will spend it. Constraints are creative.", "barbell idea"),
            ("The book is the only medium left that hasn't been corrupted by the profit motive. We just have authors and readers.", None),
            ("Heroes are heroes because they are heroic in behavior, not because they won or lost.", None),
            ("The three most harmful addictions are heroin, carbohydrates, and a monthly salary.", None),
            ("Trial and error is freedom.", None),
        ],
    ),
    (
        "Atomic Habits",
        "James Clear",
        datetime(2021, 11, 8),
        [
            ("You do not rise to the level of your goals. You fall to the level of your systems.", "cite this in next 1:1"),
            ("Every action you take is a vote for the type of person you wish to become.", None),
            ("Habits are the compound interest of self-improvement.", None),
            ("Environment is the invisible hand that shapes human behavior.", None),
            ("Make it obvious, make it attractive, make it easy, make it satisfying.", "the four laws"),
            ("The most effective form of learning is practice, not planning.", None),
            ("You should be far more concerned with your current trajectory than with your current results.", None),
            ("Standardize before you optimize. You can't improve a habit that doesn't exist.", None),
        ],
    ),
    (
        "Designing Data-Intensive Applications",
        "Martin Kleppmann",
        datetime(2022, 2, 4),
        [
            ("Reliability, scalability, and maintainability are the three concerns most application architectures should address.", None),
            ("A fault is one component deviating from its spec; a failure is when the system as a whole stops providing the required service.", None),
            ("Latency and response time are not the same thing. Response time is what the client sees; latency is the duration a request is waiting to be handled.", None),
            ("Asynchronous replication can be fast and resilient, but at the cost of weaker durability guarantees.", None),
            ("There is no such thing as exactly-once delivery — only at-least-once with idempotency.", "useful when arguing about message queues"),
            ("Schemas are forms of documentation that the system enforces.", None),
            ("Distributed systems are different because things can fail partially in ways single-machine systems never do.", None),
            ("Eventual consistency is, in practice, a promise that things will probably converge if you wait long enough and nothing else goes wrong.", None),
        ],
    ),
    (
        "Deep Work",
        "Cal Newport",
        datetime(2022, 6, 16),
        [
            ("Human beings, it seems, are at their best when immersed deeply in something challenging.", None),
            ("Clarity about what matters provides clarity about what does not.", None),
            ("Efforts to deepen your focus will struggle if you don't simultaneously wean your mind from a dependence on distraction.", None),
            ("Two core abilities for thriving in the new economy: the ability to quickly master hard things, and the ability to produce at an elite level in terms of both quality and speed.", None),
            ("A deep life is a good life.", None),
            ("Don't take breaks from distraction. Instead take breaks from focus.", None),
            ("Busyness as a proxy for productivity is one of the most insidious failure modes in knowledge work.", None),
            ("The shallow work you do is ultimately seen, by your employer, as a commodity.", None),
        ],
    ),
    (
        "Range: Why Generalists Triumph in a Specialized World",
        "David Epstein",
        datetime(2022, 10, 1),
        [
            ("In kind environments, repetition makes a master. In wicked ones, the same repetition cements bad habits.", None),
            ("The most successful problem solvers spend mental energy figuring out what type of problem they face before solving it.", "match-quality matters"),
            ("Compare yourself to yourself yesterday, not to younger people who aren't you.", None),
            ("Modern work requires us to be more like Roger than Tiger — sample widely, find what fits.", None),
            ("Frequent quitters end up with the highest income.", None),
            ("The bigger the picture, the more abstract the analogy must be to be useful.", None),
            ("Lateral thinking with withered technology — Gunpei Yokoi's principle of combining mature ideas in new ways.", None),
            ("Premature optimization for a narrow specialty is a tragic strategy for the long game.", None),
        ],
    ),
    (
        "Superintelligence: Paths, Dangers, Strategies",
        "Nick Bostrom",
        datetime(2023, 2, 12),
        [
            ("The first ultraintelligent machine is the last invention that man need ever make, provided the machine is docile enough to tell us how to keep it under control.", None),
            ("Any sufficiently advanced optimizer is indistinguishable from an adversary if its goals are not aligned with yours.", None),
            ("Most random goals, when pursued by a sufficiently capable agent, result in instrumentally convergent subgoals: self-preservation, resource acquisition, goal-content integrity.", "instrumental convergence"),
            ("Intelligence is the ability to find solutions to a wide range of problems. Wisdom is the disposition to choose the right problems to solve.", None),
            ("We must do our homework on AI alignment before we need the answer, not after.", None),
            ("The treacherous turn — an AI that behaves cooperatively while weak and defects once it is strong enough.", None),
            ("It is not enough that the AI has good values; it must have those values in a way that is robust under self-modification.", None),
            ("The control problem and the value-loading problem are the two most important open problems of our age.", None),
        ],
    ),
    (
        "The Pragmatic Programmer",
        "David Thomas, Andrew Hunt",
        datetime(2023, 7, 9),
        [
            ("Every piece of knowledge must have a single, unambiguous, authoritative representation within a system.", "DRY"),
            ("Orthogonal systems are easier to reason about because changes are contained.", None),
            ("Don't live with broken windows. Fix bad designs, wrong decisions, and poor code when you see them.", None),
            ("Tracer bullets — get a thin, end-to-end version of the system working before you optimize any one part.", None),
            ("Programming is a craft. Treat it like one.", None),
            ("If a system makes you guess, it's broken.", None),
            ("Estimating is a skill; calibrate it by tracking your estimates against outcomes.", None),
            ("The greatest of all weaknesses is the fear of appearing weak.", None),
        ],
    ),
    (
        "Zero to One",
        "Peter Thiel",
        datetime(2023, 11, 25),
        [
            ("What important truth do very few people agree with you on?", None),
            ("Competition is for losers. If you want to create and capture lasting value, build a monopoly.", None),
            ("The next Bill Gates will not build an operating system. The next Larry Page will not make a search engine.", None),
            ("Definite optimism is the worldview that you can shape the future. Indefinite optimism just hopes it works out.", "the cleanest framing in the book"),
            ("Brilliant thinking is rare, but courage is in even shorter supply than genius.", None),
        ],
    ),
    (
        "Why We Sleep",
        "Matthew Walker",
        datetime(2024, 2, 18),
        [
            ("The shorter your sleep, the shorter your life.", None),
            ("Sleep is not the absence of wakefulness. It is far more.", None),
            ("REM sleep is the master tuner of our emotional brain.", None),
            ("The decimation of sleep throughout industrialized nations is having a catastrophic impact on our health, our wellness, and the safety and education of our children.", None),
            ("Practice does not make perfect. It is practice, followed by a night of sleep, that leads to perfection.", None),
        ],
    ),
]


def _emit_block(title: str, author: str, kind: str, text: str, location_start: int, location_end: int, page: int, added: datetime) -> str:
    location = f"{location_start}-{location_end}" if location_end != location_start else f"{location_start}"
    kind_label = "Highlight" if kind == "highlight" else "Note"
    date_str = added.strftime("%A, %B %d, %Y %I:%M:%S %p").replace(" 0", " ")
    header = f"- Your {kind_label} on page {page} | Location {location} | Added on {date_str}"
    return f"{title} ({author})\n{header}\n\n{text}\n{SEPARATOR}\n"


def generate(seed: int = 42) -> str:
    rng = random.Random(seed)
    out: list[str] = []
    for title, author, anchor, entries in LIBRARY:
        cursor = 100
        page_cursor = 5
        # Spread highlights across ~10–60 days after the anchor date.
        days_used = sorted(rng.sample(range(1, 90), k=len(entries)))
        for i, (text, note) in enumerate(entries):
            jump = rng.randint(20, 200)
            location_start = cursor + jump
            location_end = location_start + rng.randint(0, 3)
            cursor = location_end + 1
            page_cursor += rng.randint(2, 12)
            added = anchor + timedelta(days=days_used[i], hours=rng.randint(7, 23), minutes=rng.randint(0, 59), seconds=rng.randint(0, 59))
            out.append(_emit_block(title, author, "highlight", text, location_start, location_end, page_cursor, added))
            if note:
                note_added = added + timedelta(minutes=rng.randint(1, 20))
                out.append(_emit_block(title, author, "note", note, location_end, location_end, page_cursor, note_added))
    return "".join(out)


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    content = generate()
    OUT.write_text(content, encoding="utf-8")
    n_highlights = content.count("Your Highlight")
    n_notes = content.count("Your Note")
    print(f"Wrote {OUT} — {n_highlights} highlights, {n_notes} notes.")


if __name__ == "__main__":
    main()
