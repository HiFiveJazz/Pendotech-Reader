# PendoTECH PressureMAT Serial Data Logger

Read live pressures from a PendoTECH PressureMAT over RS-232 — **no vendor software required**.  

- 📄 Outputs a timestamped CSV file  
- 🖥️ Prints live readings to the console  

**Supported Devices:**
- PMAT2
- PMAT2P
- PMAT3
- PMAT3P
- PMAT4A
- PMAT4R
- PMAT3A
- PMAT2A
- PMAT2F
- PMAT2HR
- PMAT-S
- PMAT-SHR
- PMAT-DAQ

><u>⚠️ **Disclaimer:**</u> 
> This project is **not affiliated with PendoTECH**.It communicates directly with the device’s serial **report stream** and does not use or bundle any PendoTECH software or licenses.

## Hardware and Setup

**You will need:**

- A standard USB-to-RS-232 adapter cable  
- A PressureMAT (PMAT) device  
- A computer  

> <u> ⚙️ **Note**</u>  
> This code was tested only on the **PressureMAT 4A**.  
> However, it should work with any of the above models, provided they use RS-232 and follow the same communication protocol.

## Device Setup (on the PressureMAT)

On the PressureMAT menus, for each channel you want to read:

- Navigate to:  
  **Input Programming → Comm Port = Sio Report**

- If there’s a **global reporting interval**, you may enable/start it.  
  (Polling will still work even without a periodic auto-report.)


> <u> ⚙️ **Note**</u>  
> This script actively polls the device using the `AZK` command and does **NOT** depend on the auto-report cadence. 

## Usage

1. **Close** any vendor GUI that might be holding the COM port.  
2. **Connect** the RS-232 cable from the PressureMAT to the computer's USB port.   
3. **Edit** `PORT = "COM3"` at the top of `pendotech.py` if your COM port differs.  
> ⚙️ <u> **Note (Windows):** </u>  
> You can find the correct COM port number by opening:  
> **Device Manager → Ports (COM & LPT)**  
> Look for your **USB-to-RS232 adapter** (e.g., `USB Serial Port (COM3)`),  
> and update the `PORT` value in the script accordingly.
4. **Run** the script:

```python
python pendotech.py
```
5. **Close** the script using `Ctrl+C`
> <u> ⚙️ **Note**</u>  
> 📄 This will save the polled data to `pmat_poll.csv` in your **current working directory** (the folder where you run the script).

### CSV Format

The script writes to `pmat_poll.csv` with the following columns:

| time (local) | p1    | p2    | p3    | p4    | raw                                   |
|--------------|-------|-------|-------|-------|---------------------------------------|
| 09:14:10.472 | 0.000 | 0.200 | -0.500| 0.000 | AZ,00000.01,4, ... AZ,00000.03,4, ... |

- **time (local):** Timestamp when the frame was received (milliseconds precision)  
- **p1–p4:** Parsed pressure values from the device (units depend on PMAT config)  
- **raw:** Raw RS-232 frame(s) as received from the PressureMAT




## What it Does
<li>Opens a serial port to a PressureMAT over USB.</li>
<li>Polls using the AZK command (half-duplex request/response).</li>
<li>Parses the framed reply (DLE/STX … DLE/ETX) and extracts P1–P4 from the AZ,... rows.</li>
<l>Logs to pmat_poll.csv with columns: time, p1, p2, p3, p4, raw</l>
<li>time is local wall-clock HH:MM:SS.mmm</li>
<li>raw contains the compacted AZ,... chunks for traceability</li>
<li>Prints live values to the console.</li>

### Serial Settings

The script defaults to:

- **Port:** `COM3` (change `PORT` in the code if needed)  
- **Baud rate:** `9600`  
- **Format:** `8-N-1`

> <u> ⚙️ **Note**</u>  
> Some documentation or older tools mention `1200 7-E-1` or `7-O-1`.  
> In testing, only **9600 8-N-1** worked reliably.  
> If you get no replies, try the legacy settings by updating `BAUD`, `parity`, `bytesize`, and `stopbits` in the code, and/or use a null-modem adapter.

### Protocol Notes

The PressureMAT wraps payloads in a framed message:

```
DLE STX … DLE ETX
```

Inside the frame are one or more `AZ,...` rows. Example:

```
AZ,00000.01,4,        0.0,        0.0,        0.5,        0.5,01734,X,X,X,X,X,18
AZ,00000.03,4,        0.0,        0.0,        0.2,        0.2,01734,X,X,X,X,X,1C
AZ,00000.05,4,        0.0,        0.0,       -0.5,       -0.5,01734,X,X,X,X,X,FA
AZ,00000.07,4,        0.0,        0.0,        0.0,        0.0,01734,X,X,X,X,X,1C
```

- `.01 → P1`
- `.03 → P2`
- `.05 → P3`
- `.07 → P4`

The script extracts the **last numeric field** from each chunk (the pressure value), being tolerant of:
- Extra spaces
- Occasional Unicode minus signs

It polls with `AZK` and enforces a **small inter-request gap** (half-duplex etiquette) to avoid overruns.


## Safety & Disclaimers

Use at your own risk. Validate readings against your process requirements. This project is for data access and observability and does not control the PressureMAT.

## Contributing

Pull requests are welcome! 🙌  

Helpful areas include:  

- 🔌 Auto-detecting serial settings  
- ✅ Robust checksum verification (the last hex field per `AZ` line)  
- 📦 Packaging (e.g., `pipx` runnable), adding CLI options, and logging levels  
- 🧩 Support for additional device families/models

