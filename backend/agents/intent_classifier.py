import re
from enum import Enum


class Intent(str, Enum):
    REQUIREMENTS = "requirements"
    DOCUMENT = "document"
    EPIC_STORY = "epic_story"
    PROCESS_MAP = "process_map"
    DATA_ANALYSIS = "data_analysis"
    JIRA = "jira"
    KNOWLEDGE = "knowledge"
    CODE_IMPACT = "code_impact"
    GENERAL = "general"


class DocType(str, Enum):
    BRD = "brd"
    FRD = "frd"
    PRD = "prd"
    USER_STORY = "user_story"
    USER_GUIDE = "user_guide"
    NONE = "none"


_DOC_PATTERNS: list[tuple[DocType, list[str]]] = [
    (DocType.BRD, [r"brd", r"business req", r"business requirements? doc"]),
    (DocType.FRD, [r"frd", r"functional req", r"functional requirements? doc"]),
    (DocType.PRD, [r"prd", r"product req", r"product requirements? doc"]),
    (DocType.USER_STORY, [r"user stor", r"acceptance criteria"]),
    (DocType.USER_GUIDE, [r"user guide", r"user manual", r"end.?user doc"]),
]

_GENERATE = r"(generate|create|write|draft|produce|make|build)"

_EPIC = [r"\bepic", r"decompose", r"break.?down.*(feature|req)", r"sprint backlog", r"story point"]
_REQ = [r"gather req", r"elicit req", r"requirements? for", r"stakeholder interview", r"interview.*stakeholder"]
_PROCESS = [
    r"map.*(process|workflow|flow)",
    r"process.*(map|diagram|flow|model)",
    r"(flowchart|bpmn|swimlane|swim.?lane)",
    r"(as.?is|to.?be).*(process|flow|diagram)",
    r"workflow diagram",
    r"sequence diagram",
    r"state diagram",
    r"draw.*process",
    r"visuali[sz]e.*process",
]
_DATA = [
    r"analy[sz]e.*(data|csv|excel|file|dataset|report)",
    r"(data|csv|excel|file|dataset|report).*analy",
    r"(chart|graph|plot|visuali[sz]e|dashboard)",
    r"(trend|insight|kpi|metric)",
    r"uploaded.*data",
    r"data.*upload",
]
_KNOWLEDGE = [
    r"domain.*(knowledge|doc|context)",
    r"knowledge.*(base|doc|upload)",
    r"(from|based on|according to).*(document|pdf|doc|file|upload)",
    r"uploaded.*(pdf|doc|document|file)",
    r"what does.*(document|policy|guide|manual|spec|requirement).*(say|state|mention|cover)",
    r"find.*(in|from).*(document|knowledge|pdf)",
    r"search.*(document|knowledge)",
]
_CODE_IMPACT = [
    r"code.*(impact|change|affect|modify)",
    r"impact.*(code|file|module|service|class|function)",
    r"(which|what).*(file|module|class|service|component).*(affected|changed|impacted|need)",
    r"(affect|impact|change).*(codebase|repository|repo|source)",
    r"code.*(analysis|review|scan|audit)",
    r"(git|repo|repository).*(anal|impact|change)",
    r"impact analysis",
    r"technical impact",
]
_JIRA = [
    r"\bjira\b",
    r"azure.?devops",
    r"\blinear\b",
    r"push.*(ticket|issue|story|epic|backlog)",
    r"(ticket|issue|story|epic|backlog).*(push|create|sync|send)",
    r"pull.*(sprint|backlog|issue|ticket)",
    r"(sprint|backlog|issue|ticket).*(pull|fetch|get|show|list)",
    r"sync.*(jira|devops|alm)",
    r"create.*ticket",
    r"log.*ticket",
]


def classify_intent(message: str) -> tuple[Intent, DocType]:
    msg = message.lower()

    # Code impact analysis
    for p in _CODE_IMPACT:
        if re.search(p, msg):
            return Intent.CODE_IMPACT, DocType.NONE

    # Domain knowledge RAG
    for p in _KNOWLEDGE:
        if re.search(p, msg):
            return Intent.KNOWLEDGE, DocType.NONE

    # JIRA / ALM
    for p in _JIRA:
        if re.search(p, msg):
            return Intent.JIRA, DocType.NONE

    # Process mapping
    for p in _PROCESS:
        if re.search(p, msg):
            return Intent.PROCESS_MAP, DocType.NONE

    # Data analysis
    for p in _DATA:
        if re.search(p, msg):
            return Intent.DATA_ANALYSIS, DocType.NONE

    # Document generation
    for doc_type, patterns in _DOC_PATTERNS:
        for p in patterns:
            if re.search(p, msg):
                return Intent.DOCUMENT, doc_type

    if re.search(_GENERATE, msg):
        for doc_type, patterns in _DOC_PATTERNS:
            for p in patterns:
                if re.search(p, msg):
                    return Intent.DOCUMENT, doc_type

    # Epic/Story
    for p in _EPIC:
        if re.search(p, msg):
            return Intent.EPIC_STORY, DocType.NONE

    # Requirements elicitation
    for p in _REQ:
        if re.search(p, msg):
            return Intent.REQUIREMENTS, DocType.NONE

    return Intent.GENERAL, DocType.NONE
