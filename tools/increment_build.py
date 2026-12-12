import os
import re

def increment_build():
    version_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "version.py")
    
    if not os.path.exists(version_file):
        with open(version_file, "w") as f:
            f.write("BUILD_NUMBER = 100\n")
        return 100
        
    with open(version_file, "r") as f:
        content = f.read()
        
    match = re.search(r"BUILD_NUMBER\s*=\s*(\d+)", content)
    if match:
        current_build = int(match.group(1))
        new_build = current_build + 1
        new_content = re.sub(r"BUILD_NUMBER\s*=\s*\d+", f"BUILD_NUMBER = {new_build}", content)
        with open(version_file, "w") as f:
            f.write(new_content)
        return new_build
    else:
        with open(version_file, "a") as f:
            f.write("\nBUILD_NUMBER = 100\n")
        return 100

if __name__ == "__main__":
    new_val = increment_build()
    print(f"Build number incremented to {new_val}")
