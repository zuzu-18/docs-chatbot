"""Replies that need no AI: small talk, and which questions to suggest next."""
import re

HELP = "Ask me about Pradeep's work, projects, skills or experience."
CANNOT = f"I can't answer that one. {HELP}"
NOT_IN_NOTES = "I can't find that in Pradeep's notes. You could email him at zuzupradeep@gmail.com, or try one of these."

SMALL_TALK = [(re.compile(pattern), reply) for pattern, reply in [
    (r"(h+i+|h+e+y+|hel+o+|yo|hola|namaste|vanakkam|good (morning|afternoon|evening))( (there|all|bro|sir|pradeep|bot|\w))?",
     f"Hi! I'm Pradeep's chatbot. {HELP}"),
    (r"((hi|hey|hello) )?(how are (you|u)|how r u|how is it going|hows it going|whats up|sup)( (doing|today|bro))*",
     f"I'm doing well, thanks for asking! {HELP}"),
    (r"((hi|hey|hello) )?(who|what) (are|r) (you|u)|are you (pradeep|real|human|a bot|a robot|an ai)|what is this|what(s| is) your name",
     f"I'm a chatbot that answers from Pradeep's project notes. I'm not Pradeep himself. {HELP}"),
    (r"help|what can (you|u) do|what can i ask( you)?|how does this work",
     "I can tell you about Pradeep's Kubernetes work, databases, CI/CD, cloud costs, security, projects and background. "
     "Each answer comes with the notes it is based on."),
    (r"(ok(ay)? )?(thanks?|thank (you|u)|thx|ty)( (you|so much|a lot|bro|man))*|(ok(ay)?|cool|nice|great|good|awesome|super)( (one|job|answer))?",
     "You're welcome! Is there anything else you'd like to know about Pradeep?"),
    (r"(good ?)?bye+( bye+)?|see (you|ya)|good night",
     "Bye! If you'd like to talk to Pradeep, email him at zuzupradeep@gmail.com."),
]]

# One question that each note answers, so every suggestion has an answer.
SUGGEST = {
    "About Pradeep": "How can I contact him?",
    "About Pradeep: Experience": "What is his current role?",
    "About Pradeep: Education": "Where did he study?",
    "About Pradeep: Skills": "What are his main skills?",
    "About Pradeep: AI tools": "Which AI tools does he use?",
    "Projects: High-availability PostgreSQL": "How fast is the database failover?",
    "Projects: Autoscaling app": "How does the autoscaling app handle a bad release?",
    "Projects: Signed container images": "How does he keep unsigned images out of a cluster?",
    "Projects: PostgreSQL restore drill": "How does he test database restores?",
    "Projects: Blue/green on Kubernetes": "How does his blue/green project work?",
    "Projects: Serverless resume": "How is his resume site built?",
    "Projects: Status page": "What does his status page check?",
    "Projects: Docs chatbot": "How was this chatbot built?",
    "Work results: Slow search": "How did he fix the slow search?",
    "Work results: Database backups": "How did he speed up backups?",
    "Work results: Cloud costs": "How did he cut cloud costs?",
    "Work results: Deploy pipeline": "What does his deploy pipeline do?",
    "Work results: Going live": "What does he do after going live?",
    "Work results: Self-hosted tools": "What does he self-host?",
    "Work results: Security": "How did he improve security?",
    "Work results: Domains and access": "How does he control who can open an app?",
    "Work results: Monitoring": "What monitoring does he use?",
    "Work results: IT support": "What IT systems does he manage?",
}
START = ["About Pradeep: Experience", "Work results: Cloud costs", "Projects: High-availability PostgreSQL",
         "Work results: Slow search", "About Pradeep: Skills", "Projects: Docs chatbot", "About Pradeep"]


def plain(text):
    return " ".join(re.sub(r"[^\w\s]", "", text.lower()).split())


def small_talk(question):
    words = plain(question)
    return next((reply for pattern, reply in SMALL_TALK if pattern.fullmatch(words)), None)


def suggest(titles, asked):
    """Up to three questions: first about the other notes that matched, then general ones. Never a repeat."""
    done = {plain(q) for q in asked}
    # The first note is the one the answer is mostly about, so it comes last.
    order = dict.fromkeys([*titles[1:], *START, *titles[:1]])
    return [SUGGEST[t] for t in order if t in SUGGEST and plain(SUGGEST[t]) not in done][:3]
