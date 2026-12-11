"""Local scoring phrases, with case-sensitive player surface forms."""
import re

TOKEN = r"(?:[A-Z]\. )+[A-Z]\.|(?:[A-Z]\.){2,}|[A-Z][A-Za-z]*(?:[-'’][A-Za-z]+)*['’]?"
NAME = rf"(?!(?:A|An|Then|The|Two|Three|He|They|After|Later|Meanwhile|But|However)\b)(?:{TOKEN})(?: (?:{TOKEN}|\"[A-Z][a-z]+\")){{0,2}}?"
ROLE = r"(?:(?:rookie|unheralded) )?(?:(?:fullback|FB|QB|WR|TE|RB|K|CB|S|LB|wide receiver|running back|tight end|quarterback|placekicker|kicker) )?"
WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
NUM = r"(?:\d+|" + "|".join(WORDS) + r")"
DIST = rf"(?:(?:an? )?(?P<yards>{NUM})[- ]yards?|(?P<one>a yard|one yard))"
TD = r"(?:TD|touchdown)"
S = rf"(?P<scorer>{NAME})"
P = rf"(?P<passer>{NAME})"
# End-of-name lookahead keeps the capture from stopping after a first name.
END = r"(?=$|[,;.!?)]| (?![A-Z][a-z]))"
THROW = r"(?:threw|throwing|completed?|completing|making|made|tossed|tossing)"
# Lists share a player and sometimes a unit. Only capture numbers inside the list.
ITEM = r"(?:an? )?\d+(?:[- ]yard(?:er|s)?)?"
LIST = rf"{ITEM}(?:(?:, |,? (?:and|then|&) ){ITEM})+"
DASH = r"(?:&#8212;|—|:|,|-)\s*"
MAKE = (r"(?:kicked|kicking|made|making|nailed|nailing|booted|booting|got|getting|hit|hitting|"
        r"converted|converting|would kick|would make|(?:was )?connected on|(?:successfully )?put away|"
        rf"gave (?:the )?(?:{TOKEN})|who managed to get|tied the game with|would then end the half with|"
        rf"got (?:the )?(?:{TOKEN}) closer with)")
FG_START = rf"{S}(?: (?:then )?{MAKE}|['’]s?) (?:(?:the |a )?(?:game-winning|game-tying|go-ahead|another) )?"
RULES = [
    ("kick_retry", rf"{S} (?:then )?(?:nailed|made|converted) (?:a |the )?(?P<yards>\d+)-yarder (?:as time expired|for the win)"),
    ("run_in_summary", rf"with a {S} {DIST} run and a field goal, but [^,.]+ would score"),
    ("fg_list", rf"(?P<distances>{LIST}) field goals? (?:by|from) {ROLE}{S}{END}"),
    ("fg", rf"scored with (?:another |a ){S} field goal"),
    ("pass_td", rf"{P} (?:answered|responded|countered) with {DIST} {TD} pass to {ROLE}{S}{END}"),
    ("pass_follow", rf"followed by {ROLE}{S} on {DIST} {TD} pass"),
    ("pass_follow", rf"he found {ROLE}{S} on {DIST} {TD} pass"),
    ("kick_return_td", rf"{S} avoided tackles, and [^,.]{{1,65}} for {DIST} kickoff return {TD}"),
    ("fg", rf"{S} (?:then )?put {DIST} field goal through"),
    ("fg", rf"{FG_START}{DIST} field goal"),
    ("fg", rf"{S} {DIST} field goal"),
    ("fg", rf"{DIST} {S} field goal"),
    ("fg", rf"{S} kicked (?:another|his (?:second|third|fourth)) field goal(?:, this time| of the day)? from (?P<yards>\d+) yards"),
    ("fg_list", rf"{FG_START}(?P<distances>{LIST}) field goals?"),
    ("fg_list", rf"field goals in the (?:first|second|third|fourth) quarter:\s*{S} got them from (?P<distances>{LIST}) yards out"),
    ("fg_list", rf"his successful (?P<distances>{LIST}) field goals"),
    ("rush_list", rf"{S} (?:got|getting|had) (?P<distances>{LIST}) {TD} runs?"),
    ("rush_td", rf"{DIST} {TD} run (?:from|by) {ROLE}{S}{END}"),
    ("rush_td", rf"{S}, [^,.]{{1,75}}, broke out with {DIST} {TD} run"),
    ("pass_td", rf"{P}(?:, [^,.]{{1,60}},)? (?:{THROW}|got|getting|connected on) {DIST} {TD} (?:screen )?pass to {ROLE}{S}{END}"),
    ("pass_td", rf"{P} {THROW} {DIST} {TD} pass to the [^,.]{{1,45}}, caught by {ROLE}{S}{END}"),
    ("pass_td", rf"(?:WR|TE|RB|FB|wide receiver|tight end|running back) {S} (?:got|getting) {DIST} {TD} pass(?! (?:to|from))\b"),
    ("fumble_return_td", rf"{S} recovered [^,.]{{0,65}}?fumble[^,.]{{0,65}}? in the end ?zone for a {TD}"),
    ("return", rf"{S}['’]s? {DIST} (?P<kind>fumble|interception|kickoff|punt) return (?:for a )?{TD}"),

    ("fg_list", rf"{S} field goals? \((?P<distances>{LIST})\)"),
    ("fg_list", rf"field goals by {S}\s*{DASH}from (?P<distances>{LIST})"),
    ("fg", rf"{DIST} field goal placekicker {S}{END}"),
    ("fg", rf"{S} (?:again )?in the (?:first|second|third|fourth) quarter as he (?:booted|made|kicked) {DIST} field goal"),
    ("pass_td", rf"{DIST} {TD} pass from {ROLE}{P} to {ROLE}{S}{END}"),
    ("pass_td", rf"{DIST} {TD} pass to (?:opposing )?{ROLE}{S}{END}"),
    ("pass_td", rf"{P} and {S} hooked up with each other (?:again )?on {DIST} {TD} pass"),
    ("fumble_return_td", rf"{S} (?:would )?strip [^,.]{{1,80}} of the ball and go (?P<yards>\d+)(?: |&#160;|\xa0)yards? for a touchdown"),
    ("safety", rf"{S} (?:sacking|sacked) [^,.]{{1,80}} in the end zone for a safety"),
    ("pass_td", rf"{P}(?: {THROW}|['’]s?) {DIST} {TD} (?:pass|strike) to {ROLE}{S}{END}"),
    ("pass_td", rf"{S} (?:caught|catching|hauled in) {DIST} {TD} pass from {ROLE}{P}{END}"),
    ("pass_td", rf"{P} (?:found|finding|connected with|connecting with|hooked up with|hooking up with) {ROLE}{S} (?:again )?(?:on|for) (?:a laser )?{DIST} {TD} pass"),
    ("rush_td", rf"{S}(?: \([^()]+\))?(?: (?:got|getting|had|ran|scored on|helping out(?: the cause)? on)|['’]s?) {DIST} {TD} run"),
    ("rush_td", rf"{S} ran (?P<yards>{NUM}) yards? for a touchdown"),
    ("fg", rf"{DIST} field goal (?:by|from) {ROLE}{S}{END}"),
    ("return", rf"{S} (?:returned|returning) (?:an? |the )?(?:(?:game|half)['’]s opening |opening )?(?P<kind>interception|fumble|kickoff|punt) (?P<yards>{NUM})(?: |&#160;|\xa0)yards? for a touchdown"),
    ("safety", r"(?:(?:end ?zone|tackled) for a safety|(?:given|awarded|recorded|scored) a safety)"),
    ("fg_list", rf"{S} (?:kicked|made|booted|nailed) field goals of (?P<distances>\d+(?:, \d+)*(?:,? and \d+)?) yards"),
]
RULES = [(kind, re.compile(r"\b" + pattern)) for kind, pattern in RULES]

# A plural scoring cue licenses abbreviated throws only in its connected list.
PASS_LIST = re.compile(
    rf"\b{P} (?:throwing|threw|completed) (?:a pair of|two|three|four|five|six|seven) {TD} passes\s*{DASH}"
)
PASS_ITEM = re.compile(rf"(?:an? )?(?P<yards>\d+)-yarder to {ROLE}{S}{END}")
JOIN = re.compile(
    r"(?:,? (?:and |followed (?:in the (?:first|second|third|fourth) quarter )?by )|, )"
)
