import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent
os.environ.setdefault("HF_HOME", str(ROOT / "data" / "hf-cache"))
DEFAULT_EMBEDDING_MODEL = "minishlab/potion-base-8M"
DEFAULT_SUMMARY_MODEL = "openai/gpt-oss-20b"
ENV_KEYS = {"GROQ_API_KEY", "GROQ_SUMMARY_MODEL", "EMBEDDING_MODEL"}


def load_env(path=ROOT / ".env"):
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, separator, value = line.partition("=")
        name = name.strip()
        if separator and name in ENV_KEYS:
            value = value.strip()
            if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
                value = value[1:-1]
            os.environ.setdefault(name, value)
