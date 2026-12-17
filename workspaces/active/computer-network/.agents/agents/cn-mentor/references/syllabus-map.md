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

Confirmed chapter decompositions use the identifier format `C<chapter> P<part>-K<unit>` (for example, `C1 P1-K1`), mapping to lowercase slug `c<chapter>-p<part>-k<unit>` and module path `visualizers/chapters/ch<0-padded-chapter>/p<part>-k<unit>.js` (for example, `visualizers/chapters/ch01/p1-k1.js`). Append new chapter tables only after running DECOMPOSE and confirming boundaries with the learner. When updating this file inside the live course workspace, note that the stored repository copy needs mirror sync back to retain `Live-paired` parity.

### Chapter 1 (`lecture/01-computer_networks_and_the_internet.pdf`, 71 pages, 0 `❖` markers)

| Unit ID | Slides (Unique) | Focus | Core Topics | Visualizer Module |
| --- | --- | --- | --- | --- |
| `C1 P1-K1` | 3–9 (5) | Concept | End vs. intermediate systems, ISPs, P2P vs. broadcast (bus/star), circuit vs. packet switching, TDM/FDM | `visualizers/chapters/ch01/p1-k1.js` |
| `C1 P1-K2` | 10–22 (10) | Concept | LAN/MAN/WAN, stub/access/core, Tier 1–3 ISPs, guided/unguided media, UTP Cat 3–8, fiber, spectrum, Ex. 1A | Planned |
| `C1 P1-K3` | 23–31 (8) | Concept | Enterprise Ethernet, Wi-Fi (IEEE 802.11), DSL/DSLAM, Cable/HFC, FTTH/PON (OLT, splitter, ONU), 2G/3G/4G LTE | Planned |
| `C1 P2-K1` | 32–40 (7) | Quantitative | Bottleneck throughput, packet loss, 4 delays (`L/R`, `d/s`), CBR circuit delay, 200 vs. 250 m/us speeds, Ex. 1B | Planned |
| `C1 P2-K2` | 41–48 (6) | Concept | Protocol definition, API vs. protocol, 7-layer ISO/OSI model, SAP/SDU/PDU vertical vs. peer exchange | Planned |
| `C1 P2-K3` | 49–54 (5) | Concept | 5-layer TCP/IP (8th edition vs. RFC 1122 4 layers), OSI vs. TCP/IP, encapsulation, unit names, apps preview | Planned |
| `C1 P3-K1` | 55–59 (5) | Concept | CIA triad, malware (virus, worm, Trojan, spyware), DoS/attacks, DDoS (TFN, Trinoo, Stacheldraht) | Planned |
| `C1 P3-K2` | 60–63 (4) | Concept | Internet milestones (1961–2007), IP address vs. DNS name, IETF, RFC, Ch. 1 summary | Planned |
| `C1 P3-K3` | 64–71 (8) | Lab & Terms | Lab 1 (`ipconfig`, `ifconfig`, `ping`, `tracert`, Wireshark, Npcap, TLS/QUIC hints), Ch. 2 pointer, acronyms | Planned |
