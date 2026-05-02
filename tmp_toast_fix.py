import re

files_to_fix = [
    ('web/frontend/src/views/Novels.vue', 'inject'),
    ('web/frontend/src/views/DatabaseManager.vue', 'inject'),
    ('web/frontend/src/views/References.vue', 'inject'),
    ('web/frontend/src/views/Dashboard.vue', 'inject'),
    ('web/frontend/src/views/CustomAPI.vue', 'inject'),
    ('web/frontend/src/views/Characters.vue', 'store'),
]

for fpath, mode in files_to_fix:
    with open(fpath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content
    
    if mode == 'inject':
        content = content.replace("const toast = inject('toast')", "import { showToast } from '../utils/toast'")
        content = re.sub(r"if \(toast\) toast\(([^,)]+)(?:,\s*([^)]+))?\)", r"showToast(\1, \2)", content)
        content = re.sub(r"if \(toast\) toast\(([^)]+)\)", r"showToast(\1)", content)
        content = content.replace("inject('toast'),", "")
        if "inject" not in content and "inject" in original.split("const toast = inject")[0]:
            pass
        lines = content.split('\n')
        new_lines = []
        for line in lines:
            if "inject('toast')" in line and "const toast" not in line:
                continue
            if line.strip() == "inject('toast')," or line.strip() == "inject('toast')":
                continue
            new_lines.append(line)
        content = '\n'.join(new_lines)
    
    elif mode == 'store':
        content = content.replace(
            "import { useToastStore } from '../stores/toast'",
            "import { showToast } from '../utils/toast'"
        )
        content = re.sub(r"const toastStore = useToastStore\(\)\s*\n?", '', content)
        content = content.replace("toastStore.success(", "showToast(")
        content = content.replace("toastStore.error(", "showToast(")
        content = content.replace("toastStore.warning(", "showToast(")
        content = content.replace("toastStore.info(", "showToast(")
        content = content.replace("toastStore.show(", "showToast(")
    
    if content != original:
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f'{fpath}: MODIFIED')
    else:
        print(f'{fpath}: no change')
