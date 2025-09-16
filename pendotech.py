# pendotech.py
import re, time, csv, traceback
from datetime import datetime
import serial

PORT = "COM3"
BAUD = 9600
READ_TIMEOUT = 0.05         # 50 ms
FRAME_DEADLINE = 0.7       # seconds to complete a frame
RETRY_ON_TIMEOUT = 2        # resend AZK this many times
REQUEST = b"AZK\r\n"
MIN_GAP_BETWEEN_REQUESTS = 0.08  # 80 ms

CSV_PATH = "pmat_poll.csv"
DLE, STX, ETX = 0x10, 0x02, 0x03

def ts():
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]

def printable(bs: bytes) -> str:
    return "".join(chr(x) if 32 <= x <= 126 else " " for x in bs)

def split_az_chunks(payload_text: str) -> list[str]:
    starts = [m.start() for m in re.finditer(r"AZ,", payload_text)]
    chunks = []
    for i, a in enumerate(starts):
        b = starts[i+1] if i+1 < len(starts) else len(payload_text)
        chunk = payload_text[a:b].strip()
        chunks.append(re.sub(r"\s+", " ", chunk))
    return chunks

def extract_values(chunks: list[str]):
    vals = []
    for ch in chunks:
        rev = ch[::-1]
        substring = rev[19:]
        space_index = substring.find(" ")
        if space_index != -1:
            substring = substring[:space_index]
        val_str = substring[::-1]
        try:
            vals.append(float(val_str.strip().replace("−", "-")))
        except ValueError:
            vals.append(0.0)
    while len(vals) < 4:
        vals.append(0.0)
    return tuple(vals[:4])

def find_frame(buf: bytearray):
    i = buf.find(bytes([DLE, STX]))
    if i == -1:
        return None, buf[-1024:]
    if i > 0:
        del buf[:i+2]  # drop up to & incl STX
    j = buf.find(bytes([DLE, ETX]))
    if j == -1:
        return None, buf[-4096:]
    payload = bytes(buf[:j])
    del buf[:j+2]      # consume payload + ETX
    return payload, buf

def main():
    print(f"{ts()}  START: opening {PORT} @ {BAUD} 8-N-1")
    try:
        ser = serial.Serial(
            PORT,
            baudrate=BAUD,
            bytesize=serial.EIGHTBITS,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            timeout=READ_TIMEOUT,
            xonxoff=False, rtscts=False, dsrdtr=False,
            write_timeout=0.2,
        )
    except Exception as e:
        print(f"{ts()}  ERROR opening port: {e}")
        print(traceback.format_exc())
        return

    try:
        ser.setDTR(True); ser.setRTS(True)
        print(f"{ts()}  Port open. DTR/RTS asserted.")
        rxbuf = bytearray()
        timeouts = 0
        req_count = 0

        with open(CSV_PATH, "w", newline="", buffering=1_048_576) as f:
            w = csv.writer(f)
            w.writerow(["time", "p1", "p2", "p3", "p4", "raw"])

            print(f"{ts()}  ENTERING POLL LOOP… (Ctrl+C to stop)")
            while True:
                t_req = time.time()
                try:
                    ser.write(REQUEST); ser.flush()
                    req_count += 1
                except Exception as e:
                    print(f"{ts()}  WRITE ERROR: {e}")
                    print(traceback.format_exc())
                    time.sleep(0.2)
                    continue

                deadline = t_req + FRAME_DEADLINE
                payload = None
                attempts_left = RETRY_ON_TIMEOUT

                while True:
                    payload, rxbuf = find_frame(rxbuf)
                    if payload is not None:
                        break

                    try:
                        chunk = ser.read(4096)
                    except Exception as e:
                        print(f"{ts()}  READ ERROR: {e}")
                        chunk = b""
                    if chunk:
                        rxbuf.extend(chunk)
                        continue

                    if time.time() > deadline:
                        if attempts_left > 0:
                            attempts_left -= 1
                            try:
                                time.sleep(MIN_GAP_BETWEEN_REQUESTS)
                                ser.write(REQUEST); ser.flush()
                                req_count += 1
                                deadline = time.time() + FRAME_DEADLINE
                                continue
                            except Exception as e:
                                print(f"{ts()}  RETRY WRITE ERROR: {e}")
                                break
                        else:
                            timeouts += 1
                            print(f"{ts()}  (timeout; total={timeouts}, sent={req_count})")
                            w.writerow([ts(), "", "", "", "", ""])
                            break

                if payload is not None:
                    txt = printable(payload)
                    chunks = split_az_chunks(txt)
                    p1, p2, p3, p4 = extract_values(chunks)
                    raw_line = "  ".join(chunks)
                    print(f"{ts()}  P1={p1:+.3f}  P2={p2:+.3f}  P3={p3:+.3f}  P4={p4:+.3f}")
                    w.writerow([ts(), p1, p2, p3, p4, raw_line])

                gap = MIN_GAP_BETWEEN_REQUESTS - (time.time() - t_req)
                if gap > 0:
                    time.sleep(gap)
    except KeyboardInterrupt:
        print(f"{ts()}  KeyboardInterrupt — exiting.")
    except Exception as e:
        print(f"{ts()}  FATAL: {e}")
        print(traceback.format_exc())
    finally:
        try:
            ser.close()
            print(f"{ts()}  Closed. CSV saved: {CSV_PATH}")
        except Exception:
            pass

if __name__ == "__main__":
    print(f"{ts()}  __main__ reached — launching main()")
    main()
