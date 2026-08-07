import os
import re

#############code and filename in ,file out############
def code_recombine(code, filename, idx, suffix, ori_folder_path, opt_folder_path):
    """
    recombine code from llm into scop part of .c file.
    params:
    1. code: code scop from llm (must have \n at the beginning and end);
    2. filename: basename of file;
    3. org_folder_path: path of original code file;
    4. opt_folder_path: path of opt code file.
    example:
    code_recombine("\ntest\n\test\n", "1222121111_0", "./poly_code", "./opt_code")

    """

    pattern = r"(?<=#pragma scop).+(?=#pragma endscop)"
    replacement = "\n" + code

    org_file_path = os.path.join(ori_folder_path, filename + ".check.c")
    opt_file_path = os.path.join(opt_folder_path, filename + f"_{idx}"+f".{suffix}.c")

    with open(org_file_path, "r") as f:
        code_org = f.read()

        code_opt = re.sub(pattern, replacement, code_org, flags=re.DOTALL)


    os.makedirs(os.path.dirname(opt_file_path), exist_ok=True)

    with open(opt_file_path, "w") as f:
        f.write(code_opt)
    return opt_file_path