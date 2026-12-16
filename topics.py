"""Web Host Lens: hook lines, thumbnail text, topic hashtags and b-roll
searches per page type. Used by make_short.py and make_long.py.

Each rule: path (regex on the URL path), title (regex with named groups on
the cleaned title), hook (spoken + shown on the first frame of Shorts),
thumb / sub (long-video thumbnail), tags (groups turned into hashtags),
short_title (optional YouTube title for the Short; the page title is used otherwise).
{n} is the number of points in the Short.
"""

RULES = [
    {"path": r"^/versus/", "title": r"^(?P<a>.+?) vs\.? (?P<b>.+?)(:|$)",
     "hook": "{a} or {b}? Here's the real price difference.",
     "short_title": "{a} vs {b}: the real price difference",
     "thumb": "{a} vs {b}", "sub": "Real price difference", "tags": ["a", "b"]},
    {"path": r"^/providers/[^/]+/[^/]+", "title": r"^Is (?P<p>.+?) good for (?P<c>.+?)\?",
     "hook": "Is {p} good for {c}? Here's what we found.",
     "thumb": "{p} in {c}", "sub": "Worth it?", "tags": ["p", "c"]},
    {"path": r"^/providers/", "title": r"^(?P<p>.+?) hosting review",
     "hook": "Thinking about {p}? Check this before you buy.",
     "short_title": "{p} hosting review: check this before you buy",
     "thumb": "{p} review", "sub": "Plans, renewal, limits", "tags": ["p"]},
    {"path": r"^/pricing-history/", "title": r"^(?P<p>.+?) hosting price history",
     "hook": "What does {p} really cost after renewal?",
     "short_title": "{p} renewal price: what it really costs",
     "thumb": "{p} renewal price", "sub": "Price history", "tags": ["p"]},
    {"path": r"^/tutorials/", "title": r"set up a website on (?P<p>.+?)( \(|$)",
     "hook": "Setting up a site on {p}? Don't skip these steps.",
     "short_title": "How to set up a website on {p}: steps not to skip",
     "thumb": "{p} setup", "sub": "Step by step", "tags": ["p"]},
    {"path": r"^/migrate/", "title": r"^Migrate from (?P<a>.+?) to (?P<b>.+?)(:|$)",
     "hook": "Moving from {a} to {b}? Read this first.",
     "thumb": "{a} to {b}", "sub": "Migration checklist", "tags": ["a", "b"]},
    {"path": r"^/countries/[^/]+/domains", "title": r"^\.(?P<tld>[a-z]+) domain registration in (?P<c>.+?)(:|$)",
     "hook": "Registering a .{tld} domain? Read this first.",
     "short_title": "Registering a .{tld} domain in {c}? Read this first",
     "thumb": ".{tld} domains", "sub": "Rules and renewal", "tags": ["c"]},
    {"path": r"^/countries/", "title": r"^Best web hosting in (?P<c>.+?)(:|$)",
     "hook": "Hosting a website in {c}? Check this first.",
     "thumb": "Hosting in {c}", "sub": "Local vs global", "tags": ["c"]},
    {"path": r"^/markets/", "title": r"^Web hosting in (?P<c>.+?)(:|$)",
     "hook": "Hosting a website in {c}? Check this first.",
     "short_title": "Web hosting in {c}: what to check first",
     "thumb": "Hosting in {c}", "sub": "What to check", "tags": ["c"]},
    {"path": r"^/services/", "title": r"^(?P<s>.+?) comparison and buyer guide",
     "hook": "Choosing {s_l}? {n} things to check first.",
     "short_title": "How to choose {s_l}: {n} things to check",
     "thumb": "{s}", "sub": "Buyer checklist", "tags": []},
]
# Shorts pick these page types only when nothing else is fresh: research files and
# domain-rule pages drew the fewest views on the channel.
LOW_PRIORITY_SHORTS = [r"^/markets/", r"^/countries/[^/]+/domains"]

DEFAULT = {"hook": "{t}: {n} things to know.", "thumb": "{t}", "sub": "Quick guide"}

# Pixabay searches: first matching keyword set wins; DEFAULT_QUERIES always follow.
BROLL_QUERIES = [
    (("wordpress", "blog", "tutorial", "set up a website"), ["blogging laptop", "website design laptop"]),
    (("domain", "dns", ".np", ".lk"), ["internet network", "typing laptop"]),
    (("security", "ssl", "tls", "backup"), ["cyber security", "data storage"]),
    (("cdn", "content delivery"), ["global network", "fiber optic"]),
    (("migrate",), ["data transfer", "server room"]),
    (("price", "pricing", "renewal", "versus", " vs "), ["online payment", "credit card laptop"]),
]
DEFAULT_QUERIES = ["server room", "data center", "coding laptop"]
