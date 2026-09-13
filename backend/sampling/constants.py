"""抽样模块常量。"""

LEVEL5_ORDER = ("易", "较易", "中等", "较难", "难")

DEFAULT_SEED = 20260907
DEFAULT_N_PARTICIPANTS = 50
DEFAULT_PER_LEVEL = 3
DEFAULT_MODE = "unused_first"  # unused_first | deal
DEFAULT_MAX_TEXT_LENGTH = 130

VALID_MODES = ("unused_first", "deal")

# 指图用语：不单独匹配「图」，避免误伤「图书」等
FIGURE_REF_PATTERNS = (
    "如图",
    "见图",
    "下图",
    "上图",
    "左图",
    "右图",
    "附图",
    "图示",
    "图中",
    "看图",
    "读图",
    "根据图",
    "如下图",
    "示意图",
)

# 缺表用语，与缺图同属「题目依赖未呈现的视觉材料」
TABLE_REF_PATTERNS = (
    "如下表",
    "见表",
    "表中",
    "根据表",
    "下表",
    "上表",
)

VISUAL_REF_PATTERNS = FIGURE_REF_PATTERNS + TABLE_REF_PATTERNS
