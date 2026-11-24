# Persona And Task Chain

## Persona Principle

Persona is not the analysis unit. It only explains why a task failure matters.

Do not invent age, gender, occupation, or lifestyle from product category. Amazon reviews often reveal task roles more reliably than demographic identity.

In beta reports, personas must answer: `what does this role change in the VOC reading?`

If the answer is only "this buyer uses wires/cables/tools", the persona is too generic and should be downgraded to a task label.

## Demographic Evidence Gate

When the user asks for gender, age, or demographic percentages, do not guess from review volume.

Use this gate:

| Evidence Type | Can It Support Demographic Claims? | Examples | Report Action |
| --- | --- | --- | --- |
| Explicit demographic field | Yes | CSV field states gender/age/occupation | Count and show the denominator. |
| Explicit review wording | Limited | "as a marine mechanic", "my husband and I", "I use this in my upholstery shop" | Use only for the stated role or identity; do not extrapolate to all buyers. |
| Username/avatar/photo/voice/style | No | reviewer name, profile photo, hand in image, writing tone | Mark as weak/unsupported; do not count. |
| Product category stereotype | No | tools are "male", crafts are "female", DIY is "30-45" | Reject as demographic fantasy. |

If demographic evidence is unsupported, write it plainly:

`当前评论库不能支持男女比例或年龄比例。可支持的是任务角色画像：谁在什么任务里遇到什么不可判断点。`

This is not avoiding the user's question. It protects the report from false precision.

## Persona Evidence Levels

| Level | Definition | Report Use |
| --- | --- | --- |
| Explicit persona | Review directly says occupation, role, identity, or use context. | Can be used in persona cards. |
| Inferred persona | Task wording implies a likely role, such as repair, wiring, boating, labeling, workshop. | Mark as inferred. |
| Unsupported persona | Only product words or generic praise exist. | Do not write a persona claim. |

## Persona Card Fields

Use only when evidence supports them:

- persona label
- evidence level
- source rows
- task they are doing
- what they need to judge before purchase
- failure consequence
- what this persona changes in the VOC reading
- confidence and missing evidence

Do not write demographic fantasy such as "30-45 year old male engineer" unless the evidence directly supports it. For Amazon reviews, task roles such as recycler, electrician, DIY repair user, installer, or label-protection user are usually safer than age/gender personas.

## Task Role Vs Visual Casting

Separate two outputs:

1. `任务角色画像`: evidence-bounded roles that explain VOC judgment.
2. `运营画面角色`: visual scene/casting guidance that helps operations express the task.

Task roles must come from reviews, Q&A, image reviews, or listing evidence. Visual casting may describe task context, such as adult hands, workbench, craft table, outdoor tarp, vehicle engine bay, boat cover, label harness, workshop, warehouse, or home repair scene, when the task evidence supports it.

Do not turn visual casting into demographic claims. For example, "adult hands operating on a tarp in an outdoor repair scene" is acceptable; "35-year-old male outdoor worker" is not acceptable unless the evidence or brand brief says so.

## Task Chain Stages

Use this journey:

1. Pre-purchase judgment: parameters, material, size, compatibility, proof, value.
2. Received item and trust confirmation: actual product matches promise, packaging, label, instructions, certification.
3. Preparation and selection: user can quickly choose correct size, material, model, or boundary.
4. Use or installation: user can shrink, seal, inspect, repair, protect, label, or connect.
5. Post-use durability: waterproofing, adhesion, cracking, discoloration, loosening, corrosion, leakage.
6. Repurchase/recommend/churn: satisfaction repurchase, backup purchase, forced replacement, switching, not recommending.

## Stage Output

For every stage, state:

- user task
- pre-purchase or pre-use uncertainty
- failure mode
- consequence
- evidence rows
- VOC intuition
- confidence

The task chain should not be a scenario list. Each stage must say:

`what the buyer needs to judge -> what cannot be judged or what fails -> what happens if it fails`

If a stage cannot produce this chain, keep it as a weak observation rather than a main report section.

## VOC Intuition

VOC intuition should read like practical PM judgment.

It should answer:

- What is the buyer really afraid of?
- Where in the task does the uncertainty appear?
- What happens if it fails?
- Is the evidence strong, weak, or only a hypothesis?

Useful pattern:

`这一步真正危险的不是{表面问题}，而是用户在{具体任务}里无法提前判断{关键变量}，所以失败后会{后果}。`

But do not force the exact pattern if it sounds unnatural. The test is whether the sentence helps the user see the task failure more clearly.

Bad:

`用户关注电线电缆、标签、可视化，因此要强化页面。`

Good:

`用户买 clear 不是只为了颜色，而是想在施工后看见内部有没有压好、胶有没有流到位、后面会不会进水；如果页面没有给这种检查证据，他买前只能赌。`

Good:

`用户买剥线机不是买一块机器，而是买“少扶线、少重调、连续把线送过刀口”；如果机器让他一直扶线、重喂、重调，它就没有完成省人工的任务。`

Good:

`当前评论不能告诉我们买家男女比例，但能告诉我们有一类"户外/船用维修任务"：他们把 grommet 装在 tarp 或 sail cover 上，真正担心的是几周后生锈、割布、要拆掉重做。运营画面应该表现这个任务边界，而不是编一个年龄性别画像。`

## Calibration Rules

Use prior trial learning only as rules:

- clear heat shrink showed that "clear" can be a task proof value, not just a color or appearance label.
- wire stripper showed that a second report can have row tags and still fail if it does not tell the task-failure story.
- Do not copy either report as a fixed template. Extract the quality rule and adapt it to the current product task.
