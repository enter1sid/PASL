import os
import subprocess

def check_file(path):
    exists = os.path.exists(path)
    print(f"{'✅' if exists else '❌'} {path}")
    return exists

def check_dir(path):
    exists = os.path.isdir(path)
    print(f"{'✅' if exists else '❌'} {path}")
    return exists

def run_tests():
    print("Running pytest...")
    result = subprocess.run([".venv/bin/pytest", "tests/unit/test_initialization.py"], capture_output=True, text=True)
    if result.returncode == 0:
        print("✅ Pytest passed")
        return True
    else:
        print(f"❌ Pytest failed:\n{result.stdout}\n{result.stderr}")
        return False

def main():
    checks = [
        check_dir("src/pasl"),
        check_dir("tests"),
        check_dir("docs"),
        check_file("docs/development-rules.md"),
        check_file("docs/roadmap.md"),
        check_file("docs/architecture.md"),
        check_file("docs/contracts.md"),
        check_file("pyproject.toml"),
        run_tests()
    ]
    
    if all(checks):
        print("\nPHASE 0 COMPLETE")
    else:
        print("\nPHASE 0 NOT COMPLETE")

if __name__ == "__main__":
    main()
