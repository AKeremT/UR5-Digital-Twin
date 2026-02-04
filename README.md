# 🤖 UR5 Digital Twin with LLM Control

A complete Digital Twin simulation of a UR5 robot arm controlled by natural language commands via a local Large Language Model (LLM). This project bridges **ROS 2 Humble** (backend physics & motion planning) with **Unity** (high-fidelity visualization) and uses **Llama 3.2** (via LM Studio) to interpret user commands like *"Pick up the blue ball and put it in the red box."*

![Project Banner](https://via.placeholder.com/1000x400?text=Unity+ROS2+Digital+Twin+Simulation)

![unknown_2026 02 02-20 59_clip_1_1](https://github.com/user-attachments/assets/fa90dc70-bd2c-4cf9-b004-ffffdba256f5)

---

## 🏗 System Architecture

- **Brain (AI):** Llama 3.2-3B running locally via LM Studio
- **Body (Control):** ROS 2 Humble & MoveIt running in a Docker container
- **Eyes (Visualization):** Unity 2022.3 running natively on Windows

---

## 🚀 Prerequisites

You do **not** need to install ROS 2 natively on Windows/Linux. You only need:

1. **[Docker Desktop](https://www.docker.com/products/docker-desktop/)** - To run the robot operating system in a container
2. **[Unity Hub](https://unity.com/download)** - Editor version 2022.3 or later
3. **[LM Studio](https://lmstudio.ai/)** - To host the local AI model
4. **[VcXsrv (XLaunch)](https://sourceforge.net/projects/vcxsrv/)** - (Optional) Only required if you want to view the raw Gazebo debug window

---

## 🛠️ Installation & Setup Guide

### Step 1: Clone the Repository

Open your terminal or command prompt and run:
```bash
git clone https://github.com/YOUR_USERNAME/UR5-Digital-Twin.git
cd UR5-Digital-Twin
```

### Step 2: Setup the AI (LM Studio)

1. Open **LM Studio**
2. Search for and download the **Llama-3.2-3B-Instruct** model
3. Navigate to the **Local Server** tab (double-arrow icon on the left)
4. Select the downloaded model from the top dropdown menu
5. **Crucial:** Ensure the server port is set to **1234**
6. Click **Start Server**

### Step 3: Setup Unity (Visuals)

1. Open **Unity Hub**
2. Click **Add** > **Add project from disk**
3. Select the `unity_project` folder located inside this repository
4. Open the project in the Editor
5. In the Unity top menu, go to **Robotics** > **ROS Settings**
6. Set **ROS IP Address** to `127.0.0.1` (or `localhost`)
7. Set **ROS Port** to `10000`
8. Press the **Play (▶)** button

**Note:** You will see "Connected" in the top left corner only after completing Step 4.

### Step 4: Start ROS 2 Backend (Docker)

This step automatically builds the ROS workspace and starts the robot controllers inside a Docker container.

**If using XLaunch (Optional):**
- Start XLaunch with the following settings:
  - Select **Multiple Windows**
  - Set **Display Number** to `-1`
  - Check **"Disable access control"** (Important!)

**Start Docker Container:**

1. Open PowerShell or Terminal in the main `UR5-Digital-Twin` directory
2. Run the following commands:
```bash
cd docker
docker-compose up --build
```

3. Wait for the build process to finish
4. The system is ready when you see: `[unity_endpoint] Starting server on port 10000`

---

## 🎮 How to Use

Once Unity is in Play mode and the Docker terminal shows the success message:

1. Focus on the terminal running Docker (or the Python input prompt if visible)
2. Type a natural language command to control the robot

### Example Commands

**Basic Movements:**
- "Home" (Return to starting position)
- "Right"
- "Left"
- "Back"

**Pick & Place Tasks:**
- "Put blue ball in red box"
- "Put green ball in blue  box"

The LLM will interpret your intent, generate the JSON command, and the robot will perform the action smoothly in the Unity simulation.

---

## 🔧 Troubleshooting

### Unity Robot Not Moving?
- Ensure the docker-compose terminal is running and shows "Connected"
- Check if the ROS IP in Unity settings matches your localhost (`127.0.0.1`)

### "Command Not Understood" Error?
- Ensure the LM Studio server is running on port `1234`
- Check if your firewall is blocking local connections

### Docker Graphics Issues?
- If using XLaunch, ensure "Disable access control" is checked
- If not using XLaunch, you can ignore X11 errors; the Unity simulation will still work

---

## 📄 License

This project is open-source and available under the MIT License. Feel free to use, modify, and distribute this software.
