"""One-command dev launcher: seed if needed, then API + student UI + teacher UI."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def ensure_seeded() -> None:
    sys.path.insert(0, str(ROOT))
    from sqlalchemy import func, select
    from sqlalchemy.orm import Session

    from app.config import Settings
    from app.db.models import Resource
    from app.db.session import build_engine, init_db

    settings = Settings()
    engine = build_engine(settings)
    init_db(engine)
    with Session(engine) as db:
        count = db.execute(select(func.count()).select_from(Resource)).scalar_one()
    if count == 0:
        print("Knowledge base is empty — seeding (first run downloads BGE-M3)...")
        from scripts.seed_kb import seed_kb

        report = seed_kb(settings)
        print(f"Seeded {report.n_resources} resources ({report.n_cases} case tasks).")


def main() -> None:
    ensure_seeded()
    processes = [
        (
            sys.executable, "-m", "uvicorn", "app.main:create_app", "--factory",
            "--host", "127.0.0.1", "--port", "8000",
        ),
        (
            sys.executable, "-m", "streamlit", "run", "app/ui/student_app.py",
            "--server.port", "8501", "--browser.gatherUsageStats", "false",
        ),
        (
            sys.executable, "-m", "streamlit", "run", "app/ui/teacher_app.py",
            "--server.port", "8502", "--browser.gatherUsageStats", "false",
        ),
    ]
    children = [subprocess.Popen(list(cmd), cwd=str(ROOT)) for cmd in processes]
    print("API:        http://127.0.0.1:8000/docs")
    print("Student UI: http://127.0.0.1:8501")
    print("Teacher UI: http://127.0.0.1:8502 (username starts with teacher_)")
    print("Ctrl+C to stop everything.")
    try:
        for child in children:
            child.wait()
    except KeyboardInterrupt:
        for child in children:
            child.terminate()


if __name__ == "__main__":
    main()
