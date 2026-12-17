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
