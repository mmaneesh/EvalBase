import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for path in (ROOT / "scripts",
             ROOT / ".agents" / "skills" / "evalbase-run" / "scripts",
             ROOT / ".agents" / "skills" / "evalbase-rules" / "scripts",
             ROOT / ".agents" / "skills" / "evalbase-examples" / "scripts",
             ROOT / ".agents" / "skills" / "evalbase-error-analysis" / "scripts",
             ROOT / ".agents" / "skills" / "evalbase-judge-check" / "scripts"):
    sys.path.insert(0, str(path))
