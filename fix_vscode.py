# -*- coding: utf-8 -*-
"""
一键修复 STM32 项目复制 .vscode 后的两个常见坑：
1. settings.json 缺少 Drivers/CMSIS/Include/** 头文件路径（core_cm3.h 找不到 -> 红波浪线）
2. tasks.json 烧录命令里的固件名还是旧项目名（如 TIM.elf）-> 按 F8 烧错程序

用法：
  python fix_vscode.py                 自动扫描 STM32__learn 下所有项目
  python fix_vscode.py <项目文件夹>...  只修复指定的项目（可拖文件夹到 bat 上）
"""
import os
import re
import sys

ROOT = r"C:\Users\19480\Documents\STM32__learn"
CMSIS_LINE = '"${workspaceFolder}/Drivers/CMSIS/Include/**"'
CORE_LINE = '"${workspaceFolder}/Drivers/CMSIS/Core/Include/**"'
# 匹配写死的固件名，例如 program build/Debug/TIM.elf
ELF_PAT = re.compile(r"(program build/Debug/)[A-Za-z0-9_\-]+\.elf")


def read_file(path):
    raw = open(path, "rb").read()
    bom = raw.startswith(b"\xef\xbb\xbf")
    return raw.decode("utf-8-sig"), bom


def write_file(path, text, bom):
    data = ("\ufeff" if bom else "") + text
    open(path, "wb").write(data.encode("utf-8"))


def fix_settings(path):
    """补上 Drivers/CMSIS/Include/**，已正确或不是这套配置就返回 None"""
    txt, bom = read_file(path)
    if "C_Cpp.default.includePath" not in txt:
        return None  # 用的是 compileCommands 等其它配置，不动
    if "Drivers/CMSIS/Include/**" in txt:
        return None  # 已经对了
    lines = txt.splitlines(keepends=True)
    out = []
    added = False
    for line in lines:
        out.append(line)
        if CORE_LINE in line and not added:
            indent = line[: len(line) - len(line.lstrip())]
            nl = "\r\n" if line.endswith("\r\n") else "\n"
            out.append("{}{},{}{}".format(indent, CMSIS_LINE, "", nl))
            added = True
    if not added:
        return None  # 找不到插入点，不擅自改
    write_file(path, "".join(out), bom)
    return "补上 CMSIS/Include 头文件路径（消红线）"


def fix_tasks(path, proj):
    """把烧录命令里的固件名改成 <项目名>.elf，动态配置或已正确就返回 None"""
    txt, bom = read_file(path)
    m = ELF_PAT.search(txt)
    if not m:
        return None  # 用的是 ${command:cmake.getLaunchTargetFilename} 之类动态写法，不动
    want = "program build/Debug/{}.elf".format(proj)
    if m.group(0) == want:
        return None
    new = ELF_PAT.sub(lambda _: want, txt)
    write_file(path, new, bom)
    old_name = m.group(0).split("/")[-1]
    return "固件名 {} -> {}.elf（F8 不再烧错）".format(old_name, proj)


def main():
    targets = []
    for arg in sys.argv[1:]:
        p = os.path.abspath(arg)
        if os.path.isdir(p):
            targets.append(p)
    if not targets:
        if os.path.isdir(ROOT):
            for d in sorted(os.listdir(ROOT)):
                p = os.path.join(ROOT, d)
                if os.path.isdir(p) and os.path.isdir(os.path.join(p, ".vscode")):
                    targets.append(p)

    print("=== 一键修复 VSCode 配置 ===")
    if not targets:
        print("没找到带 .vscode 的项目。")
        return

    fixed = 0
    for p in targets:
        proj = os.path.basename(p)
        vp = os.path.join(p, ".vscode")
        if not os.path.isdir(vp):
            print("[{}] 没有 .vscode 文件夹，跳过".format(proj))
            continue
        msgs = []
        s = os.path.join(vp, "settings.json")
        t = os.path.join(vp, "tasks.json")
        if os.path.exists(s):
            r = fix_settings(s)
            if r:
                msgs.append(r)
        if os.path.exists(t):
            r = fix_tasks(t, proj)
            if r:
                msgs.append(r)
        if msgs:
            fixed += 1
            print("[{}] 已修复：".format(proj))
            for m in msgs:
                print("    - " + m)
        else:
            print("[{}] 无需修改（已经是对的）".format(proj))

    print("=== 完成，共修复 {} 个项目 ===".format(fixed))
    print("提示：改完记得在 VSCode 里 Ctrl+Shift+P -> Reload Window 生效。")


if __name__ == "__main__":
    main()
