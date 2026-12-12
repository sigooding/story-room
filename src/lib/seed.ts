import {
  type Project,
  type Asset,
  type Scene,
  emptyCharacter,
  emptyShot,
  now,
  uid,
} from "./model";

export function blankProject(title: string, premise = ""): Project {
  const time = now();
  return {
    id: uid(),
    title,
    premise,
    medium: "Film",
    genre: "",
    tone: "",
    visualStyle: "",
    cover: "",
    example: false,
    createdAt: time,
    updatedAt: time,
    scenes: [],
    characters: [],
    relationships: [],
    facts: [],
    threads: [],
    twists: [],
    takes: [],
    shots: [],
    assets: [],
    decisions: [
      { id: uid(), at: time, action: "Project created", detail: title },
    ],
  };
}
export function importFountain(title: string, script: string): Project {
  const p = blankProject(title);
  const parts = script
    .replace(/\r\n/g, "\n")
    .split(/(?=^(?:INT\.|EXT\.|INT\.\/EXT\.|I\/E\.|\.(?=[A-Z]))[^\n]+$)/m)
    .filter((s) => s.trim());
  p.scenes = parts.map((part, i) => {
    const lines = part.trim().split("\n");
    const heading = /^(INT\.|EXT\.|I\/E\.|\.)/.test(lines[0])
      ? lines.shift()!
      : "INT. UNTITLED — DAY";
    return {
      id: uid(),
      title: `Scene ${i + 1}`,
      heading,
      content: lines.join("\n").trim(),
      status: "accepted",
      updatedAt: now(),
    };
  });
  return p;
}
export function exampleProject(): Project {
  const p = blankProject("The things we leave");
  p.id = "story-room-example";
  p.example = true;
  p.premise =
    "Two sisters return to their childhood home. One has found their mother’s will. The other doesn’t know.";
  p.genre = "Family drama";
  p.tone = "Intimate, bittersweet";
  p.visualStyle = "Natural light, muted greens, 35mm film";
  p.cover = "/images/story-house.jpg";
  const scripts = [
    [
      "Coming home",
      "EXT. FAMILY HOUSE — AFTERNOON",
      "The old house waits at the end of the lane. The garden has forgotten its boundaries.\n\nA car pulls up. ELLA, 34, sits behind the wheel a moment longer than she needs to.\n\nAt the front door, MARGOT, 38, is already holding the keys.\n\nMARGOT\nYou cut your hair.\n\nELLA\nSix months ago.\n\nMargot turns the key. The door sticks, just as it always did.",
    ],
    [
      "The rooms we remember",
      "INT. FAMILY HOUSE / HALLWAY — AFTERNOON",
      "Dust moves through a thin blade of sunlight. Someone has taken down the clock, but its outline remains.\n\nELLA\nIt’s smaller than I remember.\n\nMARGOT\nYou used to be smaller.\n\nElla touches the marks on the doorframe. Their names. Their heights. The years between them.",
    ],
    [
      "The letter",
      "INT. MOTHER’S HOUSE / KITCHEN — LATE AFTERNOON",
      "Late light falls across the kitchen table. A half-packed box. Two cups of tea, neither touched.\n\nElla turns a chipped mug in her hands. Margot stands at the sink, a folded letter tucked into her cardigan pocket.\n\nELLA\nDo you think she knew?\n\nMargot doesn’t turn around.\n\nMARGOT\nKnew what?\n\nELLA\nThat we’d end up here. Sorting a whole life into boxes.\n\nA long pause. Outside, the wind moves through the apple tree.\n\nMARGOT\nShe kept everything.\n\nElla looks at the boxes. Then at her sister.\n\nELLA\nNot everything.",
    ],
    [
      "A place at the table",
      "INT. MOTHER’S HOUSE / DINING ROOM — EVENING",
      "Margot lays out three plates before she notices.\n\nElla says nothing. She takes the third plate and puts it gently back in the cupboard.\n\nThey sit opposite each other. Between them, an entire table.",
    ],
    [
      "What the garden knows",
      "EXT. FAMILY HOUSE / GARDEN — DUSK",
      "The sisters stand beneath the apple tree.\n\nA place for the conversation neither has been ready to begin.",
    ],
    [
      "Leave the light on",
      "INT. FAMILY HOUSE / HALLWAY — MORNING",
      "Morning. The boxes are packed.\n\nThe final image is still a possibility: one sister leaves a light on.",
    ],
  ];
  p.scenes = scripts.map(([title, heading, content], i): Scene => ({
    id: `scene-${i + 1}`,
    title,
    heading,
    content,
    status: i < 4 ? "accepted" : "draft",
    updatedAt: now(),
  }));
  p.characters = [
    {
      ...emptyCharacter(),
      id: "ella",
      name: "Ella Bennett",
      role: "Protagonist · younger sister",
      description:
        "The one who left. Funny when she’s uncomfortable, restless when things get quiet.",
      voice: "Quick, dry, deflects with humour. A question often hides a plea.",
      objective:
        "Get through the house clearance without becoming her younger self.",
      fear: "That leaving made her a stranger to her own family.",
      appearance:
        "34. Dark, loosely cropped hair. An expressive, unguarded face.",
      costume: "Faded blue shirt, worn denim, a coat she never takes off.",
      image:
        "https://images.pexels.com/photos/3915391/pexels-photo-3915391.jpeg?auto=compress&cs=tinysrgb&w=640",
      knowledge: [
        {
          id: "k1",
          text: "The house must be cleared by the end of the week.",
          kind: "knows",
          sceneId: "scene-1",
          source: "Margot’s phone call",
          beatId: "",
        },
      ],
    },
    {
      ...emptyCharacter(),
      id: "margot",
      name: "Margot Bennett",
      role: "Deuteragonist · older sister",
      description:
        "The one who stayed. Practical, watchful, holding more than she lets on.",
      voice:
        "Measured, specific. Says the practical thing instead of the emotional one.",
      objective: "Keep control of what her sister learns about their mother.",
      secret: "She found their mother’s will before Ella arrived.",
      fear: "Being needed was the only thing that made her stay.",
      costume: "An olive cardigan with deep pockets; simple silver ring.",
      image:
        "https://images.pexels.com/photos/13870450/pexels-photo-13870450.jpeg?auto=compress&cs=tinysrgb&w=640",
      knowledge: [
        {
          id: "k2",
          text: "Their mother left a will in the kitchen drawer.",
          kind: "knows",
          sceneId: "scene-1",
          source: "Found it while clearing the house",
          beatId: "",
        },
      ],
    },
    {
      ...emptyCharacter(),
      id: "ruth",
      name: "Ruth Bennett",
      role: "Mother · absent presence",
      description:
        "Present in every object, missing from every room. Her choices set the story in motion.",
      voice: "Warm, oblique, never explained more than she had to.",
      image: "",
      knowledge: [],
    },
  ];
  p.relationships = [
    {
      id: "rel-1",
      fromId: "ella",
      toId: "margot",
      label: "Sisters",
      history:
        "Once inseparable. Ella moved away twelve years ago; Margot stayed to care for Ruth.",
      evolves: "Resentment gives way to a more honest kind of closeness.",
    },
    {
      id: "rel-2",
      fromId: "margot",
      toId: "ruth",
      label: "Mother & daughter",
      history: "Caregiving became the language of their relationship.",
      evolves: "Margot has to separate love from obligation.",
    },
  ];
  const facts = [
    "Ella and Margot are sisters.",
    "Ruth, their mother, has recently died.",
    "The family house is being cleared.",
    "Ella moved away twelve years ago.",
    "Margot stayed to care for Ruth.",
    "Margot found the will before Ella arrived.",
    "Ella does not know Margot has the will.",
    "Margot keeps the folded letter in her cardigan pocket.",
  ];
  p.facts = facts.map((text, i) => ({
    id: `fact-${i}`,
    text,
    kind: i === 5 ? "revelation" : "fact",
    sceneId: i > 5 ? "scene-3" : "scene-1",
    source: "Example project · editorial notes",
  }));
  p.threads = [
    {
      id: "thread-1",
      text: "What did their mother leave in the will?",
      status: "open",
      sceneId: "scene-3",
    },
    {
      id: "thread-2",
      text: "Why did Ella really leave twelve years ago?",
      status: "open",
      sceneId: "scene-1",
    },
    {
      id: "thread-3",
      text: "Who will keep the house?",
      status: "open",
      sceneId: "scene-4",
    },
  ];
  p.twists = [
    {
      id: "twist-1",
      text: "Their mother left the house to someone neither sister knows.",
      status: "possibility",
      sceneId: "scene-3",
    },
  ];
  p.takes = [
    {
      id: "take-1",
      sceneId: "scene-3",
      title: "Let the silence do the work",
      direction:
        "An editorial example. Margot almost tells her, then thinks better of it.",
      status: "proposal",
      source: "user",
      createdAt: now(),
      warnings: [],
      beats: [
        {
          id: "beat-1",
          speaker: "Margot",
          text: "There’s something in the drawer you should see.",
          pinned: false,
          revelation: null,
        },
        {
          id: "beat-2",
          speaker: "Action",
          text: "But her hand stays on the letter in her pocket.",
          pinned: false,
          revelation: null,
        },
      ],
    },
    {
      id: "take-2",
      sceneId: "scene-3",
      title: "A softer way in",
      direction: "An alternate editorial example, not canon.",
      status: "alternate",
      source: "user",
      createdAt: now(),
      warnings: [],
      beats: [
        {
          id: "beat-3",
          speaker: "Ella",
          text: "You don’t have to do all of this on your own. You know that, right?",
          pinned: false,
          revelation: null,
        },
      ],
    },
  ];
  const asset = (
    id: string,
    name: string,
    kind: Asset["kind"],
    url: string,
    notes: string,
    characterId = "",
  ): Asset => ({
    id,
    name,
    kind,
    notes,
    characterId,
    approvedVersionId: `${id}-v1`,
    versions: [
      {
        id: `${id}-v1`,
        url,
        label: "Reference 01",
        status: "approved",
        createdAt: now(),
      },
    ],
  });
  p.assets = [
    asset(
      "house",
      "Mother’s house",
      "location",
      p.cover,
      "Starter look reference. Late-afternoon light, worn timber, a room full of absence.",
    ),
    asset(
      "ella-ref",
      "Ella · character study",
      "character",
      p.characters[0].image,
      "Stock casting reference, not a final casting decision.",
      "ella",
    ),
    asset(
      "margot-ref",
      "Margot · character study",
      "character",
      p.characters[1].image,
      "Stock casting reference. Reserved presence; practical clothing.",
      "margot",
    ),
    asset(
      "letter",
      "The letter",
      "prop",
      "https://images.pexels.com/photos/7784601/pexels-photo-7784601.jpeg?auto=compress&cs=tinysrgb&w=1000",
      "An aged envelope; handwritten address. Sample texture reference.",
    ),
    asset(
      "afternoon",
      "The quiet of an afternoon",
      "atmosphere",
      "https://images.pexels.com/photos/9420745/pexels-photo-9420745.jpeg?auto=compress&cs=tinysrgb&w=1200",
      "Warm window light, muted natural colours. Photography: Syed Qaarif Andrabi / Pexels.",
    ),
  ];
  p.shots = [
    {
      ...emptyShot("scene-3"),
      id: "shot-1",
      title: "The space between them",
      type: "Wide",
      lens: "35mm",
      duration: 8,
      framing: "Both sisters in frame. Leave space between them.",
      beatQuote: "Late light falls across the kitchen table.",
      refs: [{ assetId: "house", versionId: "house-v1" }],
      status: "approved",
    },
    {
      ...emptyShot("scene-3"),
      id: "shot-2",
      title: "A question left hanging",
      type: "Close-up",
      lens: "85mm",
      duration: 5,
      beatQuote: "Do you think she knew?",
      refs: [{ assetId: "ella-ref", versionId: "ella-ref-v1" }],
      status: "approved",
    },
    {
      ...emptyShot("scene-3"),
      id: "shot-3",
      title: "The weight of the letter",
      type: "Insert",
      lens: "50mm",
      duration: 4,
      beatQuote: "a folded letter tucked into her cardigan pocket.",
      refs: [{ assetId: "letter", versionId: "letter-v1" }],
    },
    {
      ...emptyShot("scene-3"),
      id: "shot-4",
      title: "What Margot doesn’t say",
      type: "Medium close-up",
      lens: "50mm",
      duration: 6,
      beatQuote: "Margot doesn’t turn around.",
      refs: [{ assetId: "margot-ref", versionId: "margot-ref-v1" }],
    },
    {
      ...emptyShot("scene-1"),
      id: "shot-5",
      title: "Coming back",
      type: "Establishing",
      lens: "24mm",
      duration: 7,
      beatQuote: "The old house waits at the end of the lane.",
      refs: [{ assetId: "afternoon", versionId: "afternoon-v1" }],
    },
    {
      ...emptyShot("scene-4"),
      id: "shot-6",
      title: "The third plate",
      type: "Insert",
      duration: 5,
      beatQuote: "Margot lays out three plates before she notices.",
      refs: [{ assetId: "house", versionId: "house-v1" }],
    },
  ];
  p.decisions = [
    {
      id: "decision-1",
      at: now(),
      action: "Story foundation pinned",
      detail: "The sisters return to clear their mother’s house.",
    },
    {
      id: "decision-2",
      at: now(),
      action: "Reference approved",
      detail: "Mother’s house · Reference 01",
    },
    {
      id: "decision-3",
      at: now(),
      action: "Scene revised",
      detail: "The letter · accepted script",
    },
  ];
  return p;
}
