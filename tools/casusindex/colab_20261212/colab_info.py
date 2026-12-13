import os, subprocess, shutil, sys
print(os.cpu_count(), 'cpu;', open('/proc/meminfo').readline().strip(), ';', shutil.disk_usage('/content').free // 2**30, 'GB vrij')
print([l for l in open('/proc/cpuinfo') if 'model name' in l][0].strip())
print(subprocess.run("pip list 2>/dev/null | grep -iE '^(rdkit|lightgbm|polars|torch|numpy|pyarrow|xgboost) '", shell=True, capture_output=True, text=True).stdout, sys.version)
