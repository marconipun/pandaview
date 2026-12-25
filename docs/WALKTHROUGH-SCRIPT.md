# 3-minute walkthrough: script

Recorded on the live demo, https://pandaview.vercel.app. It covers everything the brief asks the video to show:
uploading media, reviewing and correcting findings, creating and sharing the report, and requesting and accepting a
trade quote. It also shows two extras: real AI (Gemini, with the demo AI as backup) and the People page.

## Before recording
- **Wake the server:** open the site about a minute early. The free API sleeps when unused.
- **Clean demo data:** reset the live demo just before recording, so only the seeded demo data is there.
- **Gemini on:** on Render, `ANALYSIS_PROVIDER=gemini` and `GEMINI_API_KEY` are set. Don't run many test analyses on
  the day: the free tier has a daily limit. If it runs out, the demo AI answers and the summary says so; the journey
  still works.
- **Two browser windows side by side:** Maya (manager) in one, and Pat (plumber) in a private or incognito window.
  The login page has one-tap demo buttons. Leo (landlord) can use a third window, or sign in after Maya.
- **Files to upload:** pictures with visible issues, so Gemini has something real to find (a dripping tap, cracked
  tiles, broken glass, mould, a scuffed wall), plus a short walkthrough video. Gemini only reports what it can see:
  clean show-home pictures give rooms but no findings.
- **Phone view (optional):** for the "works on a phone" moment, switch the browser to phone size (F12, device toolbar),
  or record that part on a phone.
- **Practise once.** Gemini takes a few seconds per picture (requests are spaced for the free tier); talk over it rather
  than cutting, or use 3 photos and a short video.

## Script

| Time | On screen | Say (roughly) |
|---|---|---|
| **0:00–0:10** | Login page, demo buttons | "This is PandaView, an AI-assisted inspection app. There's a demo login for each role: manager, landlord and tradesperson. The server checks every request, so each person sees only their own data." |
| **0:10–0:25** | As **Maya**: **People** page; **Add person**, a tradesperson, then the one-time link with **Copy link** (close it) | "Maya manages her own landlords and tradespeople. Adding someone creates their account and a one-time link to set their own password. She can pause or remove people, just for herself." |
| **0:25–0:40** | **Properties**, Flat 4, **Start inspection** (*Check-out*), **Start inspecting**; drag in the video and 3 photos. Progress bars fill. | "I start a check-out inspection and upload a walkthrough video and photos, from a computer or straight from a phone camera. Files upload in pieces, so a weak signal only retries one piece." |
| **0:40–1:05** | Press **Analyse evidence**: queued, then the steps (*Extracting video frames*, *Sorting into rooms*, *Drafting findings*), then ready with "Analysed by Gemini" | "Analysis runs in the background with visible steps. It takes a frame every 2.5 seconds from the video. Google's Gemini sees each picture with a reference photo of every room, picks the room with a confidence score, and drafts the issues it can see. If the free limit runs out or Gemini fails, the built-in demo AI takes over, and the summary says which one did the work." |
| **1:05–1:20** | Evidence grid: filter **Check first** (amber, under 60%); **Select** two pictures, then *Move selected to a room* | "Unsure guesses are shown first. I move these two to the right room at once. A room I choose is never changed by a later run." |
| **1:20–1:40** | Findings list: open a finding, change the severity, save; **Add finding**; delete one | "Each finding has the room, item, condition, severity, recommended action and its evidence. A video finding links to the exact second. I edit one, add one the AI missed, and delete a wrong one. The landlord sees none of this until I complete the inspection." |
| **1:40–2:00** | **Send to review**, then **Mark completed**; **Create report**; show the report and **Print / Save as PDF** | "When I'm happy, I complete the inspection and create the report: a fixed copy I can print or save as PDF." |
| **2:00–2:15** | **Share this report**: **Make link**, **Copy link**; open it in the other window and **Sign and acknowledge**; back as Maya, show *Signed*, then revoke the link | "I share a private read-only link. The recipient signs it, and I see the signature here. I can revoke the link at any time." |
| **2:15–2:35** | On a finding: **Request quotes**, tick Pat and Eve, **Send request**. In Pat's window: dashboard, the job, enter a price, **Send quote** | "Now I turn this finding into a quote request for two of my tradespeople. Pat sees only this job and sends a price. The full address appears only once their quote is accepted." |
| **2:35–3:00** | Back as Maya: the comparison (cheapest first, call/email, **Recommend**); **Accept quote**; the finding shows *Quote accepted*; mark it resolved | "Quotes are compared side by side, and I can call, email or message each tradesperson. The manager or the landlord accepts one, the others are declined, and the finding's status updates. That's the full journey." |

**Time saver:** if waiting for Eve's quote takes too long, use the ready-made Flat 4 smoke alarm request for the
compare-and-accept part (Eve £95, Pat £60). Say "here's a request where both tradespeople have already quoted."

## After recording
The recording leaves test data on the live demo (a new person, a new inspection, a signature, an accepted quote).
That's fine for the reviewers, but reset the demo data again if you want a clean demo for them.
