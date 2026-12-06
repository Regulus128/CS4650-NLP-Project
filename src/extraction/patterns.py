"""Local scoring phrases, with case-sensitive player surface forms."""
import re

TOKEN = r"(?:[A-Z]\.){2,}|[A-Z][A-Za-z]*(?:[-'’][A-Za-z]+)*"
NAME = rf"(?!(?:Then|The|He|They|After|Later|Meanwhile|But|However)\b)(?:{TOKEN})(?: (?:{TOKEN})){{0,2}}?"
ROLE = r"(?:(?:QB|WR|TE|RB|K|CB|S|LB|wide receiver|running back|tight end|quarterback|kicker) )?"
WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
NUM = r"(?:\d+|" + "|".join(WORDS) + r")"
DIST = rf"(?:(?:an? )?(?P<yards>{NUM})[- ]yards?|(?P<one>a yard|one yard))"
TD = r"(?:TD|touchdown)"
S = rf"(?P<scorer>{NAME})"
P = rf"(?P<passer>{NAME})"
# End-of-name lookahead keeps the capture from stopping after a first name.
END = r"(?=$|[,;.!?)]| (?![A-Z][a-z]))"
THROW = r"(?:threw|throwing|completed?|completing|making|made|tossed|tossing)"
RULES = [
    ("pass_td", rf"{P}(?: {THROW}|['’]s?) {DIST} {TD} (?:pass|strike) to {ROLE}{S}{END}"),
    ("pass_td", rf"{S} (?:caught|catching|hauled in) {DIST} {TD} pass from {ROLE}{P}{END}"),
    ("pass_td", rf"{P} (?:found|finding|connected with|connecting with|hooked up with|hooking up with) {ROLE}{S} (?:again )?(?:on|for) {DIST} {TD} pass"),
    ("rush_td", rf"{S}(?: (?:got|getting|had|ran|scored on)|['’]s?) {DIST} {TD} run"),
    ("rush_td", rf"{S} ran (?P<yards>{NUM}) yards? for a touchdown"),
    ("fg", rf"{S} (?:kicked|kicking|made|making|nailed|nailing|booted|booting|got|getting|hit|hitting|connected on) {DIST} field goal"),
    ("fg", rf"{DIST} field goal (?:by|from) {ROLE}{S}{END}"),
    ("return", rf"{S} (?:returned|returning) (?:an? |the )?(?P<kind>interception|fumble|kickoff|punt) (?P<yards>{NUM})(?: |&#160;|\xa0)yards? for a touchdown"),
    ("safety", r"(?:(?:end ?zone|tackled) for a safety|(?:given|awarded|recorded|scored) a safety)"),
    ("fg_list", rf"{S} (?:kicked|made|booted|nailed) field goals of (?P<distances>\d+(?:, \d+)*(?:,? and \d+)?) yards"),
]
RULES = [(kind, re.compile(r"\b" + pattern)) for kind, pattern in RULES]
