# The lab's simulator image (f1tenth_gym_ros, built in Lab 1) plus PyTorch for the RMA node.
# sim/start.sh builds it; by hand:  docker build -t f1tenth_rma_sim sim/
FROM f1tenth_gym_ros

# CPU PyTorch for Python 3.8 (the version the training image uses, docker/Dockerfile)
RUN pip3 install --no-cache-dir torch==2.1.2 --index-url https://download.pytorch.org/whl/cpu
