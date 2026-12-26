# Computer Network Syllabus Map

Relative mapping between the course lecture slides (`lecture/`), the required 8th-edition textbook (`book/computer-networking/computer networking.md`), and core exam topics. Resolve all paths relative to the workspace root.

## Chapter Alignment (`lecture/` <-> `book/`)

| Lecture File | Pages | Book Chapter | Core Topics | Exam & Math Focus |
| --- | --- | --- | --- | --- |
| `lecture/00-intro.pdf` | 15 | Course Overview | Grading (60% Exams, 20% Exercises/Midterm, 10% Participation, 10% Labs), prerequisite quiz | Prerequisite binary/hex/unit conversions |
| `lecture/01-computer_networks_and_the_internet.pdf` | 71 | Ch. 1 | Network edge/core, packet vs. circuit switching, delay/loss/throughput, protocol layers, encapsulation | Transmission (L/R), propagation (d/s), nodal delay, bottleneck throughput |
| `lecture/02-application_layer.pdf` | 91 | Ch. 2 | Client-server vs. P2P, HTTP (persistent/non-persistent, cookies, caching), SMTP/IMAP, DNS, BitTorrent | HTTP RTT calculations, DNS hierarchy & caching, P2P distribution time |
| `lecture/03-transport_layer.pdf` | 92 | Ch. 3 | Multiplexing/demultiplexing, UDP checksum, reliable data transfer (rdt, GBN, SR), TCP segment/flow/congestion control | 16-bit checksum, `seq`/`ACK` numbers, `cwnd`/`ssthresh` AIMD & slow-start traces |
| `lecture/04-network_layer.pdf` | 83 | Ch. 4 | Data plane, router architecture, IPv4 datagram, fragmentation, CIDR/subnetting, DHCP, NAT, IPv6 | Longest-prefix matching, CIDR block splitting, IPv4 fragmentation offsets, `❖` exam questions |
| `lecture/05-network_layer_control_plane.pdf` | 72 | Ch. 5 | Link-State (Dijkstra), Distance Vector (Bellman-Ford), OSPF, BGP, SDN control plane, ICMP, SNMP | Step-by-step Dijkstra & Bellman-Ford tables, count-to-infinity, AS routing, `❖` exam questions |
| `lecture/06-datalink_layer.pdf` | 69 | Ch. 6 | Link-layer services, parity/checksum/CRC, ALOHA/CSMA-CD/CSMA-CA, MAC addresses, ARP, Ethernet, switches, VLANs, MPLS | Binary CRC division & error detection, CSMA/CD efficiency, ARP vs. switch forwarding |

## Exam Marker & Scope Conventions

1. **Slide Scope Rule:** `lecture/00-intro.pdf` states that required textbook sections are identified in the slides; Chapters 7 and 8 of `book/computer-networking/computer networking.md` are outside the `lecture/01–06` slide set unless explicitly requested.
2. **Exam Question Markers (`❖`):** Slides prefixed with `❖` mark questions previously asked in exams; prioritize these patterns during MCQ practice.
3. **Practice Context (`practice/`):** Contains lab instructions, socket starter code (`UDPPingerClient.py`, `UDPPingerServer.py`), calculation sheets, and packet captures (`tcp-trace.pcapng`) for hands-on reinforcement.
4. **Edition Rule:** Per `lecture/00-intro.pdf` (page 8), the required textbook is Kurose & Ross 8th Edition (`book/computer-networking/`); exclude older 7th Edition files under `book/Kurose-7/` from default verification unless explicitly requested.

## Unit Breakdown Registry

Confirmed chapter decompositions use the identifier format `C<chapter> P<part>-K<unit>` (for example, `C1 P1-K1`) and serve as the canonical unit source for `mastery_tracker.py` (`--units-md-col 1 --unit-pattern '^C\d+\s+P\d+-K\d+$'`). Append new chapter tables only after running on-demand DECOMPOSE and confirming boundaries with the learner. When updating this file inside the live course workspace, note that the stored repository copy needs mirror sync back to retain `Live-paired` parity.

### Chapter 1 (`lecture/01-computer_networks_and_the_internet.pdf`, 71 pages, 0 `❖` markers)

| Unit ID | Slides (Unique) | Focus | Core Topics |
| --- | --- | --- | --- |
| `C1 P1-K1` | 3–9 (5) | Concept | End vs. intermediate systems, ISPs, P2P vs. broadcast (bus/star), circuit vs. packet switching, TDM/FDM |
| `C1 P1-K2` | 10–22 (10) | Concept | LAN/MAN/WAN, stub/access/core, Tier 1–3 ISPs, guided/unguided media, UTP Cat 3–8, fiber, spectrum, Ex. 1A |
| `C1 P1-K3` | 23–31 (8) | Concept | Enterprise Ethernet, Wi-Fi (IEEE 802.11), DSL/DSLAM, Cable/HFC, FTTH/PON (OLT, splitter, ONU), 2G/3G/4G LTE |
| `C1 P2-K1` | 32–40 (7) | Quantitative | Bottleneck throughput, packet loss, 4 delays (`L/R`, `d/s`), CBR circuit delay, 200 vs. 250 m/us speeds, Ex. 1B |
| `C1 P2-K2` | 41–48 (6) | Concept | Protocol definition, API vs. protocol, 7-layer ISO/OSI model, SAP/SDU/PDU vertical vs. peer exchange |
| `C1 P2-K3` | 49–54 (5) | Concept | 5-layer TCP/IP (8th edition vs. RFC 1122 4 layers), OSI vs. TCP/IP, encapsulation, unit names, apps preview |
| `C1 P3-K1` | 55–63 (9) | Concept | CIA triad, malware (virus, worm, Trojan, spyware), DoS/DDoS (TFN, Trinoo, Stacheldraht), Internet milestones (1961–2007), IP vs. DNS, IETF/RFC, Ch. 1 summary |

*Scope note:* Slides 64–71 (Lab 1 Wireshark, Ch. 2 reading pointer, and Ch. 1 acronyms) are excluded from the MCQ unit registry and handled under Lab coaching (`GUIDE & INSPECT`) when needed.

### Chapter 2 (`lecture/02-application_layer.pdf`, 91 pages, 0 `❖` markers)

| Unit ID | Slides (Unique) | Focus | Core Topics |
| --- | --- | --- | --- |
| `C2 P1-K1` | 3–17 (10) | Concept | Protocol layers, client-server vs. P2P (B/S, churn, ISP-unfriendly), IPC & Unix sockets, DNS/IPv4/ports (21=FTP, 80=HTTP, 443=HTTPS), TCP vs. UDP services, app protocols |
| `C2 P1-K2` | 18–30 (10) | Concept / Quantitative | HTTP concepts, statelessness, non-persistent vs. persistent TCP (with Sec. 2.2.2 RTT math), HTML sample, request/response ASCII formats, status codes (200/301/400/404/505), hands-on telnet |
| `C2 P1-K3` | 31–36 (5) | Concept | Cookies (`Set-cookie`, `cookie`, client file, backend DB), proxy server web caching, conditional GET (`If-modified-since`, `304 Not Modified`), HTTP summary, Ex. 2A |
| `C2 P2-K1` | 38–48 (9) | Concept | Electronic mail (UA, mail servers, mailbox/queue), SMTP (7-bit ASCII, port 25, exchange), HTTP vs. SMTP, POP3 (auth/transaction, Ex. 2B), IMAP, MIME appendix (slides 90–91) |
| `C2 P2-K2` | 49–58 (5) | Concept | DNS services (hostname-to-IP, host/mail aliasing, load distribution), `nslookup`, hierarchy (Root/IANA, TLD, Authoritative), local DNS, recursive vs. iterative queries, caching & TTL |
| `C2 P2-K3` | 59–64 (6) | Concept | DNS resource records (`A`, `NS`, `CNAME`, `MX`), 12-byte message format & 4 sections, ICANN/registrars, DDoS & DNS cache poisoning, DNS summary, Ex. 2C |
| `C2 P3-K1` | 65–74 (8) | Quantitative / Concept | Client-server vs. P2P distribution time ($D_{cs}$ vs. $D_{P2P}$) & scalability, BitTorrent (tracker, torrent, 256 kB chunks, seeds/leechers, rarest-first, top-4 unchoke/10s, optimistic unchoke/30s), Ex. 2D |
| `C2 P3-K2` | 75–80 (5) | Concept / Quantitative | Streaming video (25–30 fps, spatial/temporal compression, CBR/VBR, MPEG1/2/4), DASH (`MPD`, client rate adaptation, `# URLs = rates × segments`, Ex. 2E), CDN via DNS redirection, Ch. 2 summary |

*Scope note:* Slides 1–2 (cover/overview), 37 (Lab 2A: Domains), 81–86 (Lab 2B: UDP Pinger — exam excludes socket API coding per slide 81), and 87–89 (Ch. 3 reading pointer and acronyms; note slide 89 prints `UDP = Universal Data Protocol` whereas Kurose 8th ed. / RFC 768 is `User Datagram Protocol`) are excluded from the MCQ unit registry and handled under Lab coaching (`GUIDE & INSPECT`) when needed. Slides 90–91 (MIME Encoding) are referenced as an appendix under `C2 P2-K1`.

### Chapter 3 (`lecture/03-transport_layer.pdf`, 92 pages, 0 `❖` markers)

| Unit ID | Slides (Unique) | Focus | Core Topics |
| --- | --- | --- | --- |
| `C3 P1-K1` | 3–10 (5) | Concept | End-to-end vs. hop-by-hop services, 6 transport functions, top-down protocol layers, multiplexing/demultiplexing via IP addresses and port numbers |
| `C3 P1-K2` | 11–22 (5) | Concept / Quantitative | UDP connectionless service, 8-byte header, pseudo-header, optional checksum, 1's vs. 2's complement 16-bit checksum math, Homework 3A, UDP summary |
| `C3 P2-K1` | 23–30 (7) | Quantitative / Concept | Flow control goals, Stop-and-Wait vs. Sliding Window utilization ($\alpha = t_{prop}/t_{frame}$, $U = 1/(2\alpha+1)$ vs. $\min(1, W/(2\alpha+1))$), satellite vs. short-link examples, window size effect, Efficiency Principle |
| `C3 P2-K2` | 31–38 (8) | Concept / Quantitative | Stop-and-Wait ARQ, Go-Back-N vs. Selective Repeat ARQ (out-of-order caching, cumulative ACK/NACK, SR $n$-bit window bound), loss-$P$ max utilization formulas, performance comparison, Transport Design summary, Homework 3B |
| `C3 P3-K1` | 39–51 (9) | Concept | TCP key features (point-to-point, byte stream, MSS 536 B default, full-duplex), Send/Push/Urgent services, 20–60 B segment header (32-bit `Seq`/`ISN+1`, `Ack`, Data Offset, 6 control flags, 16-bit Window), TLV options, TCP pseudo-header checksum (RFC 1071) |
| `C3 P3-K2` | 52–56 (3) | Concept / Quantitative | TCP connection management (3-way handshake `SYN`/`SYN-ACK`/`ACK`, 4-step `FIN`/`ACK` teardown, `RST` abort, SYN flood mitigation), RTT & timeout estimation (EWMA `EstimatedRTT`, `DevRTT`, `TimeoutInterval = EstimatedRTT + 4 DevRTT`, $\alpha/\beta$ trade-offs) |
| `C3 P4-K1` | 57–68 (10) | Quantitative / Concept | DEC congestion origins, Slow Start & Congestion Avoidance (`cwnd` vs. `rwnd`, `ssthresh`, idle reset), AIMD efficiency/fairness, Fast Retransmit & Fast Recovery (TCP Reno vs. Tahoe FSM), Homework 3C, Optional Homework 3D appendix (slide 85) |
| `C3 P4-K2` | 69–77 (5) | Concept / Quantitative | TCP average throughput ($\frac{1.22 \cdot MSS}{RTT \sqrt{P}}$, $P=0$/$P=1$ bounds, RTT fairness), Explicit Congestion Notification (ECN IP `CE` + TCP `ECE`/`CWR`), TCP CUBIC appendix (slide 90, RFC 8312), TCP & Ch. 3 summaries |

*Scope note:* Slides 1–2 (cover/overview), 78–84 and 91–92 (Lab 3: Reliable Transport Protocol in C and compiler/timer hints), and 86–89 (acronyms and `TCPview`) are excluded from the MCQ unit registry and handled under Lab coaching (`GUIDE & INSPECT`) when needed. Slide 85 (Optional Homework 3D) is referenced under `C3 P4-K1`, and slide 90 (TCP CUBIC, pointed to from slides 75–76) is referenced under `C3 P4-K2`. Cross-check notes: slides 71–72 label IP header ECN bits "01"/"10" as `ECE`/`CWR`, whereas RFC 3168 / Kurose 8th ed. define IP "01"/"10" as `ECT(1)`/`ECT(0)` and place `ECE`/`CWR` in the TCP header (as slides 73–74 show); slide 34 states SR window size as $W < 2^{n-1}$ whereas Kurose 8th ed. Sec. 3.4.4 gives $W \le 2^{n-1}$; slides 60–61 write congestion-avoidance increment as `MSS/CWND` (MSS units) compared to slide 59's byte-unit `MSS*MSS/CWND`.
