# 3-minute walkthrough: script

Recorded on the live demo, https://pandaview.vercel.app. It covers everything the brief asks the video to show:
uploading media, reviewing and correcting findings, creating and sharing the report, and requesting and accepting a
trade quote.

## Before recording
- **Wake the server:** open the site about a minute early. The free API sleeps when unused.
- **Two browser windows side by side:** Maya (manager) in one, and Pat (plumber) in a private or incognito window.
  The login page has one-tap demo buttons. Leo (landlord) can use a third window, or sign in after Maya.
- **Files to upload:** a few room photos and a short walkthrough video. The repo's own demo files work:
  `backend/app/demo_assets/flat-walkthrough.mp4` (2 MB) and the `flat-*.jpg` photos. Real phone photos work too.
- **Phone view (optional):** for the "works on a phone" moment, switch the browser to phone size (F12, device toolbar),
  or record that part on a phone.
- **Practise once.** Analysis takes a few seconds; talk over it rather than cutting.

## Script

| Time | On screen | Say (roughly) |
|---|---|---|
| **0:00–0:12** | Login page, demo buttons | "This is PandaView, an AI-assisted inspection app. There's a demo login for each role: manager, landlord and tradesperson. The server checks every request, so each person sees only their own data." |
| **0:12–0:30** | As **Maya**: dashboard, then a property, then **Start inspection** (pick *Check-out*) | "Maya manages properties. I open Flat 4 and start a check-out inspection. Check-in, mid-term and general work the same way." |
| **0:30–0:50** | Press **Start inspecting** (if shown); drag in the video and 3 photos. Progress bars fill. | "I upload a walkthrough video and room photos, from a computer or straight from a phone camera. Files upload in pieces, so a weak signal only retries one piece." |
| **0:50–1:15** | Press **Analyse evidence**: queued, then the steps (*Extracting video frames*, *Sorting into rooms*, *Drafting findings*), then ready | "Analysis runs in the background with visible steps. It takes a frame every 2.5 seconds from the video, sorts every picture into a room with a confidence score, and drafts findings. If something fails, it says why and offers Retry. The AI is a mock behind an interface, so a real vision model can replace it later." |
| **1:15–1:35** | Evidence grid: filter **Check first** (amber, under 60%); **Select** two pictures, then *Move selected to a room* | "Unsure guesses are shown first. I move these two to the right room at once. A room I choose is never changed by a later run." |
| **1:35–1:55** | Findings list: open a finding, change the severity, save; **Add finding**; delete one | "Each finding has the room, item, condition, severity, recommended action and its evidence. A video finding links to the exact second. I edit one, add one the AI missed, and delete a wrong one. Nothing is shared yet." |
| **1:55–2:15** | **Send to review**, then **Mark completed**; **Create report**; show the report and **Print / Save as PDF** | "When I'm happy, I complete the inspection and create the report: a fixed copy I can print or save as PDF." |
| **2:15–2:30** | **Share this report**: **Make link**, **Copy link**; open it in the other window and **Sign and acknowledge**; back as Maya, show *Signed*, then revoke the link | "I share a private read-only link. The recipient signs it, and I see the signature here. I can revoke the link at any time." |
| **2:30–2:45** | On a finding: **Request quotes**, tick Pat and Eve, **Send request**. In Pat's window: dashboard, the job, enter a price, **Send quote** | "Now I turn this finding into a quote request for two tradespeople. Pat sees only this job and sends a price. The full address appears only once their quote is accepted." |
| **2:45–3:00** | Back as Maya: the comparison (cheapest first, call/email, **Recommend**); **Accept quote**; the finding shows *Quote accepted*; mark it resolved | "Quotes are compared side by side, and I can call, email or message each tradesperson. The manager or the landlord accepts one, the others are declined, and the finding's status updates. That's the full journey." |

**Time saver:** if waiting for Eve's quote takes too long, use the ready-made Flat 4 smoke alarm request for the
compare-and-accept part (Eve £95, Pat £60). Say "here's a request where both tradespeople have already quoted."

## After recording
The recording leaves test data on the live demo (a new inspection, a signature, an accepted quote). That's fine for the
reviewers, but reset the demo data first if you want a clean demo for them.
