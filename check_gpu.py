
import sys
import subprocess

print("=" * 55)
print("           GPU DETECTION REPORT")
print("=" * 55)

print("Python Version:", sys.version.split()[0])
print("Python Path:", sys.executable)

# Check NVIDIA GPU
print("\n--- NVIDIA GPU Detection ---")

try:
    result = subprocess.run(
        ["nvidia-smi"],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        print(result.stdout)
    else:
        print("NVIDIA GPU check failed.")
        print(result.stderr)

except FileNotFoundError:
    print("NVIDIA-SMI not found.")

# Check TensorFlow
print("\n--- TensorFlow GPU Detection ---")

try:
    import tensorflow as tf

    print("TensorFlow Version:", tf.__version__)

    gpus = tf.config.list_physical_devices("GPU")

    if gpus:
        print("GPU Detected Successfully!")
        print("Number of GPUs:", len(gpus))

        for gpu in gpus:
            print(gpu)
    else:
        print("GPU Not Detected by TensorFlow.")

except ImportError:
    print("TensorFlow is not installed.")

# Check PyTorch
print("\n--- PyTorch GPU Detection ---")

try:
    import torch

    print("PyTorch Version:", torch.__version__)
    print("CUDA Version:", torch.version.cuda)
    print("CUDA Available:", torch.cuda.is_available())

    if torch.cuda.is_available():
        print("GPU Detected Successfully!")
        print("GPU Count:", torch.cuda.device_count())

        for i in range(torch.cuda.device_count()):
            print("GPU Name:", torch.cuda.get_device_name(i))
            print(
                "GPU Memory:",
                round(
                    torch.cuda.get_device_properties(i).total_memory
                    / (1024 ** 3), 2
                ),
                "GB"
            )
    else:
        print("GPU Not Detected by PyTorch.")

except ImportError:
    print("PyTorch is not installed.")

print("\n" + "=" * 55)
print("           GPU CHECK COMPLETED")
print("=" * 55)
