/** Words on the marketing page, kept in one place so they are easy to edit. */

export const NAV = [
  { href: '#how', label: 'How it works' },
  { href: '#roles', label: 'Who it’s for' },
  { href: '#pilot', label: 'Early pilot' },
  { href: '#questions', label: 'Questions' },
]

export const STEPS: { title: string; text: string; soon?: boolean }[] = [
  { title: 'Film or photograph', text: 'Walk through the property once with your phone, or upload photos you already have.' },
  { title: 'AI sorts and drafts', text: 'Each picture goes to its room. Possible issues are written up with the moment they were seen.' },
  { title: 'You check everything', text: 'Move pictures, correct the wording, add what was missed and delete what is wrong.' },
  { title: 'Share the report', text: 'Send a private link the landlord can read and sign. You can switch it off at any time.' },
]

export const ROLES: { title: string; text: string; points: string[]; soon?: boolean; soonPoint?: number }[] = [
  {
    title: 'Property managers',
    text: 'Run check-ins, check-outs and routine visits for every property you look after.',
    points: ['Properties, rooms and photos in one place', 'Video and photo evidence for each finding', 'Final say on every result'],
  },
  {
    title: 'Landlords',
    text: 'See the condition of your property without visiting it.',
    points: ['Only your own properties', 'Findings appear after the manager’s review', 'Sign the report online'],
  },
  {
    title: 'Tradespeople',
    text: 'Get clear repair requests, with pictures, and send your price.',
    points: ['See the problem before you quote', 'Send a quote from your phone', 'Know when it’s accepted'],
  },
]

/** The link from the company's LinkedIn post. */
export const PILOT = {
  url: 'https://lnkd.in/eTT9_Wc2',
  title: 'Join the early pilot',
  text: 'PandaView is in development, and we want to build it with the people who do inspections every day. If you work in inventory, letting or property management, tell us where the admin takes the most time.',
  topicsTitle: 'What we’re working on',
  topics: [
    'Putting the right photo in the right room',
    'Less report admin at check-in, check-out and mid-term',
    'A person checking everything before it is shared',
  ],
  partners: 'Partnership ideas are welcome too.',
}

export const QUESTIONS = [
  {
    q: 'Does the AI send anything by itself?',
    a: 'No. The AI only writes drafts. A person checks them, and the landlord sees nothing the AI wrote until the manager completes the inspection.',
  },
  {
    q: 'What can I upload?',
    a: 'Photos, and walkthrough videos up to five minutes long, from a phone or a computer.',
  },
  {
    q: 'What if the AI puts a picture in the wrong room?',
    a: 'Pictures it is unsure about are listed first. Select them, move them to the right room, and your choice is kept.',
  },
  {
    q: 'Is PandaView ready to use?',
    a: 'It is an early version you can try with sample properties. The demo uses real AI to sort pictures and draft issues. If its daily limit runs out, it shows sample results instead.',
  },
  {
    q: 'Can I upload photos of a real home?',
    a: 'Please don’t use the demo for real tenants’ homes. Demo pictures are processed by Google’s AI and may be used to improve it, so use test photos only.',
  },
]
