import os, sys, re, shutil
import subprocess

rootDir = os.path.dirname(os.path.abspath(__file__))


def run_cmd(cmd, cwd=None):
    print(f"> {cmd}", flush=True)
    res = subprocess.run(cmd, cwd=cwd, shell=True)
    if res.returncode != 0:
        sys.exit(res.returncode)


def detect_vs_generator(prefer_old=False):
    # Cho phép ép generator qua biến môi trường nếu cần
    env_gen = os.environ.get("CMAKE_GENERATOR", "").strip()
    if env_gen:
        return env_gen

    # Dò phiên bản Visual Studio thực tế cài trên runner bằng vswhere
    vswhere = r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe"
    major = None
    if os.path.exists(vswhere):
        out = subprocess.check_output(
            [vswhere, "-latest", "-products", "*", "-property", "installationVersion"],
            text=True,
            errors="ignore",
        ).strip()
        if out:
            major = out.split(".")[0]

    mapping = {
        "18": "Visual Studio 18 2026",
        "17": "Visual Studio 17 2022",
        "16": "Visual Studio 16 2019",
        "15": "Visual Studio 15 2017",
    }
    if major in mapping:
        return mapping[major]

    # Nếu không dò được qua vswhere, kiểm tra danh sách generator của cmake
    cmake_help = subprocess.check_output(["cmake", "--help"], text=True, errors="ignore")
    order = (
        ["Visual Studio 16 2019", "Visual Studio 17 2022", "Visual Studio 18 2026"]
        if prefer_old
        else ["Visual Studio 18 2026", "Visual Studio 17 2022", "Visual Studio 16 2019"]
    )
    for gen in order:
        if gen in cmake_help:
            return gen

    return "Visual Studio 17 2022"


if len(sys.argv) > 1 and sys.argv[1] == "loadversion":
    os.chdir(rootDir)
    with open("CMakeLists.txt", "r", encoding="utf8") as ff:
        pattern = r"set\(VERSION_MAJOR\s*(\d+)\s*\)\nset\(VERSION_MINOR\s*(\d+)\s*\)\nset\(VERSION_PATCH\s*(\d+)\s*\)"
        match = re.findall(pattern, ff.read())[0]
        version_major, version_minor, version_patch = match
        versionstring = f"v{version_major}.{version_minor}.{version_patch}"
        print("version=" + versionstring)
        sys.exit(0)

if len(sys.argv) > 1 and sys.argv[1] == "merge":
    os.chdir(rootDir)
    merged_root = os.path.abspath(os.path.join(rootDir, "..", "merged_build"))
    out_dir = os.path.join(rootDir, "builds")
    os.makedirs(merged_root, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)

    languages = ["Chinese", "English", "Russian", "TradChinese"]
    arch_map = {"32": "x86", "64": "x64"}
    artifact_root = os.path.join(rootDir, "build")

    for lang in languages:
        dst_lang = os.path.join(merged_root, f"Release_{lang}")
        os.makedirs(dst_lang, exist_ok=True)
        copied_any = False

        for bit, arch in arch_map.items():
            candidates = [
                os.path.join(artifact_root, f"{lang}_{bit}", f"Release_{lang}"),
                os.path.join(artifact_root, f"{lang}_{bit}", f"{arch}_{lang}"),
                os.path.join(artifact_root, f"{lang}_{bit}", "build", f"{arch}_{lang}"),
                os.path.join(artifact_root, f"{arch}_{lang}"),
            ]
            for src in candidates:
                if os.path.isdir(src):
                    shutil.copytree(src, dst_lang, dirs_exist_ok=True)
                    copied_any = True

        if copied_any:
            target = os.path.join(out_dir, f"Release_{lang}.zip")
            seven_zip = r"C:\Program Files\7-Zip\7z.exe"
            if os.path.exists(seven_zip):
                run_cmd(f'"{seven_zip}" a -m0=Deflate -mx9 "{target}" "{dst_lang}"')
            else:
                shutil.make_archive(os.path.join(out_dir, f"Release_{lang}"), "zip", dst_lang)
    sys.exit(0)

vcltlFile = "https://github.com/Chuyu-Team/VC-LTL5/releases/download/v5.0.9/VC-LTL-5.0.9-Binary.7z"
vcltlFileName = "VC-LTL-5.0.9-Binary.7z"

print(sys.version)
print(__file__)
print(rootDir)


def installVCLTL():
    os.chdir(rootDir)
    temp_dir = os.path.join(rootDir, "temp")
    if os.path.exists(temp_dir):
        return
    os.makedirs(temp_dir, exist_ok=True)
    run_cmd(f'curl -Lo "{os.path.join(temp_dir, vcltlFileName)}" "{vcltlFile}"')
    run_cmd(f'7z x "{os.path.join(temp_dir, vcltlFileName)}" -o"{os.path.join(temp_dir, "VC-LTL5")}"')
    run_cmd(f'cmd /c "{os.path.join(temp_dir, "VC-LTL5", "Install.cmd")}"')


def build_langx(lang, bit):
    gen = detect_vs_generator()
    scripts_dir = os.path.join(rootDir, "scripts")
    if bit == "32":
        build_dir = os.path.join(rootDir, "build", f"x86_{lang}")
        cmd = (
            f'cmake -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DBUILD_PLUGIN=OFF -DLANGUAGE={lang} ../CMakeLists.txt '
            f'-G "{gen}" -A win32 -T host=x86 -B "{build_dir}" && '
            f'cmake --build "{build_dir}" --config Release --target ALL_BUILD -j 14'
        )
    elif bit == "64":
        build_dir = os.path.join(rootDir, "build", f"x64_{lang}")
        cmd = (
            f'cmake -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DBUILD_PLUGIN=OFF -DLANGUAGE={lang} ../CMakeLists.txt '
            f'-G "{gen}" -A x64 -T host=x64 -B "{build_dir}" && '
            f'cmake --build "{build_dir}" --config Release --target ALL_BUILD -j 14'
        )
    else:
        sys.exit(2)
    run_cmd(cmd, cwd=scripts_dir)


def build_langx_xp(lang):
    gen = detect_vs_generator(prefer_old=True)
    scripts_dir = os.path.join(rootDir, "scripts")
    build_dir = os.path.join(rootDir, "build", f"x86_{lang}_xp")
    cmd = (
        f'cmake -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DBUILD_PLUGIN=OFF -DWINXP=1 -DLANGUAGE={lang} ../CMakeLists.txt '
        f'-G "{gen}" -A win32 -B "{build_dir}" && '
        f'cmake --build "{build_dir}" --config Release --target ALL_BUILD -j 14'
    )
    run_cmd(cmd, cwd=scripts_dir)


def build_plugin(bit):
    gen = detect_vs_generator()
    scripts_dir = os.path.join(rootDir, "scripts")
    if bit == "32":
        build_dir = os.path.join(rootDir, "build", "plugin32")
        cmd = (
            f'cmake -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DBUILD_CORE=OFF -DPLUGIN=1 ../CMakeLists.txt '
            f'-G "{gen}" -A win32 -T host=x86 -B "{build_dir}" && '
            f'cmake --build "{build_dir}" --config Release --target ALL_BUILD -j 14'
        )
    elif bit == "64":
        build_dir = os.path.join(rootDir, "build", "plugin64")
        cmd = (
            f'cmake -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DBUILD_CORE=OFF -DPLUGIN=1 ../CMakeLists.txt '
            f'-G "{gen}" -A x64 -T host=x64 -B "{build_dir}" && '
            f'cmake --build "{build_dir}" --config Release --target ALL_BUILD -j 14'
        )
    else:
        sys.exit(2)
    run_cmd(cmd, cwd=scripts_dir)


installVCLTL()
scripts_dir = os.path.join(rootDir, "scripts")
cmd_arg = sys.argv[1] if len(sys.argv) > 1 else ""

if cmd_arg == "plg32":
    build_plugin("32")
elif cmd_arg == "plg64":
    build_plugin("64")
elif cmd_arg == "build":
    lang = sys.argv[2]
    bit = sys.argv[3]
    if bit == "winxp":
        build_langx_xp(lang)
    else:
        build_langx(lang, bit)
