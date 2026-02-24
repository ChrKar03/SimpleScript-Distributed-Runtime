# SimpleScript Distributed Runtime

## Project Overview
This project is a networked, distributed execution engine and interpreter written in Python for a custom scripting language called `#SIMPLESCRIPT`. The system allows multiple scripts to run concurrently as isolated threads, communicate with each other via message passing across different network nodes, and dynamically migrate their active execution state from one host to another.

## Core Architecture

### 1. The Interpreter (`Interpreter.py`)
The heart of the system is the `Interpreter` class, which parses and executes `#SIMPLESCRIPT` files. 
* **Execution Engine:** It handles variable assignment, mathematical operations, standard I/O, and thread sleeping.
* **State Management:** It keeps track of the program counter (`pos` and `line`), variables, and branch labels.
* **State Serialization:** The interpreter can serialize its entire execution state using the `pack()` method, allowing a script to be paused, sent over the network, and resumed perfectly on another machine.

### 2. Process Management (`Process.py`)
The `Process` class acts as a container for running multiple script instances (threads).
* **Thread Handling:** It instantiates `Interpreter` objects, adds them to a process group, and manages their run loops.
* **Message Buffering:** It maintains an internal buffer to route networked messages to the correct thread IDs.
* **Migration Control:** It handles removing a thread from the local process and packaging it for network migration.

### 3. Networking & IPC (`Network.py`)
The `Network` class handles all distributed node discovery and inter-process communication.
* **TCP Communication:** Used for reliable, point-to-point message passing (`msg`) and transferring script execution states (`migrate`) between nodes.
* **UDP Multicast:** Used for dynamic node discovery on the network via the `224.0.0.1` multicast group. Nodes can broadcast their presence and current load levels.
* **Process Locating:** Maintains a routing table (`proc_locate`) to track which IP address currently hosts a specific process/thread ID.

### 4. Data Structures (`Variable.py` & `Label.py`)
Helper modules that define how script data is stored in memory.
* **Variables:** Support integer and string types, uniquely identified by a `$` prefix.
* **Labels:** Track file positions for script branching and loop execution.

---

## The #SIMPLESCRIPT Language

Scripts must begin with the `#SIMPLESCRIPT` header. The language provides a basic but powerful instruction set for flow control, math, and network communication.

### Key Commands & Syntax
* **Variables:** Assigned using `SET`, supporting both literal values and program arguments (e.g., `SET $tid $argv1`).
* **Math Operations:** Includes addition (`ADD`) and subtraction (`SUB`) (e.g., `ADD $res $res $b`).
* **Control Flow:** Uses labels like `#L1`. Scripts can branch unconditionally using `BRA` or conditionally using instructions like `BEQ` (Branch if Equal) and `BLT` (Branch if Less Than).
* **Network Communication:** Scripts can send messages to specific thread IDs using `SND` and block to receive messages using `RCV`. 
* **Utilities:** Output text using `PRN`  and pause execution using `SLP`.