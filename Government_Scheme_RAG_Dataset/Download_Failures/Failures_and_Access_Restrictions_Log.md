# Download Failures & Access Restrictions Log

This log documents specific government endpoints that could not be directly downloaded via automated tools due to security controls, authentication requirements, or technical timeouts.

## 1. Gated / Blocked Endpoints Encountered

| Domain / Endpoint | Target Resource | Error / Restriction Encountered | Fallback Resolution Executed |
|---|---|---|---|
| `https://gr.maharashtra.gov.in/1145/Government-Resolutions` | Searchable Government Resolution (GR) Database | **Interactive Graphical CAPTCHA (`txtimgcode`)**: The online query portal mandates solving a dynamic session CAPTCHA to query historical records, blocking automated scrapers. | Authentic GR PDFs were successfully retrieved directly from official departmental publication archives (`mahaawaas.org` and `nsmny.mahait.org`). |
| `https://ladakibahin.maharashtra.gov.in` | Dedicated Citizen Application Portal | **HTTP 403 Forbidden (Cloudflare WAF / Anti-Bot Gate)**: Non-browser automated curl/urllib clients are blocked by the state Cloudflare edge layer. | Captured and preserved the official scheme specifications directly from the Women and Child Development Department portal (`womenchild.maharashtra.gov.in/mr/schemes/maukhayamantarai-maajhai-laadakai-bahaina-yaojanaa`). |
| `https://cmvayoshree.mahait.org` | Mukhyamantri Vayoshri Application Portal | **TCP Connection Timeout**: The dedicated MahaIT sub-portal experiences intermittent connection drops and internal network downtime. | Preserved official scheme definitions from the Social Justice and Special Assistance Department (`sjsa.maharashtra.gov.in`) and district directives. |
| `https://csr.wcdcommpune.com` | Shubhmangal Samuhik Vivah Scheme Subdomain | **HTTP 403 Forbidden (Local Server Firewall)**: Subdomain restricted to internal district administration intranet. | Extracted and verified scheme rules from the official WCD Department portal (`womenchild.maharashtra.gov.in`). |
| `https://www.dirobbwd.maharashtra.gov.in` | Legacy OBC Bahujan Directorate Subdomain | **DNS Resolution Failure (`getaddrinfo` Error 11002)**: Legacy standalone directorate domain has been decommissioned. | All official data collected from active parent departmental portal `https://obcbahujankalyan.maharashtra.gov.in`. |

## 2. Integrity Assurance
- **Zero Fabricated Content**: No synthetic or mock PDFs were generated.
- **No Unofficial Sources**: No third-party blogs or private aggregator websites were used as document sources.
