"""Ready-made carousels for free mode (no Claude key).

Each topic comes up every 4 days, so 3 per topic = about 48 days before a repeat.
Add more any time: copy one block and change the words. Keep it accurate.
"""


def _c(cover, sub, slides, question, checklist_title=None, checklist=None):
    d = {"cover": cover, "sub": sub, "question": question,
         "slides": [{"title": t, "body": b} for t, b in slides]}
    if checklist_title:
        d["checklist_title"] = checklist_title
    if checklist:
        d["checklist"] = checklist
    return d


CAROUSELS = {
    "surprising facts": [
        _c("5 facts that sound fake but are true", "Number 4 breaks brains", [
            ("Honey never spoils", "Edible honey was found in ancient Egyptian tombs. Low water and high acid stop bacteria."),
            ("Octopuses have three hearts", "Two pump blood to the gills, one pumps it to the body. Their blood is blue."),
            ("Sharks are older than trees", "Sharks: over 400 million years. The first trees: about 385 million years ago."),
            ("Bananas are berries", "Botanically, yes. Strawberries are not, because they grow from a flower with many ovaries."),
            ("A day on Venus beats its year", "One spin takes about 243 Earth days. One trip around the Sun takes about 225."),
        ], "Which one did you know?", "Fake-sounding, 100% true"),
        _c("Your body is weirder than you think", "Slide 3 is a party trick", [
            ("You're taller in the morning", "The discs in your spine squash a little during the day. You can lose about 1 cm by night."),
            ("Your stomach lining keeps renewing", "The cells lining your stomach are replaced every few days, so acid can't eat through."),
            ("You can't hum with a pinched nose", "Humming needs air to escape through your nose. Pinch it and the sound stops. Try it."),
            ("Babies have more bones than you", "Newborns have around 300 bones. Many fuse together, leaving adults with 206."),
            ("Your eyes never stop moving", "Tiny constant movements called microsaccades stop your vision from fading out."),
        ], "Which one surprised you most?", "Body facts to remember"),
        _c("History timelines that don't make sense", "Check slide 3 twice", [
            ("Cleopatra and the Moon landing", "Cleopatra lived closer in time to the Moon landing than to the building of the Great Pyramid."),
            ("Oxford is older than the Aztecs", "Teaching at Oxford existed by 1096. The Aztec capital was founded around 1325."),
            ("Mammoths outlived the first pyramids", "Woolly mammoths survived on Wrangel Island until about 4,000 years ago."),
            ("The shortest war: about 40 minutes", "The Anglo-Zanzibar War of 1896 is considered the shortest in recorded history."),
            ("Nintendo was founded in 1889", "It started out making playing cards, the same year the Eiffel Tower opened."),
        ], "Which one broke your brain?", "Timeline twists"),
    ],
    "AI and tech tips": [
        _c("5 prompts that make AI 10x more useful", "Works in ChatGPT and Claude", [
            ("Give it a role", "Start with \"Act as an expert [job].\" The answers get more specific and useful."),
            ("Make it ask you first", "End with \"Ask me 3 questions before you answer.\" It fills the gaps first."),
            ("Show one example", "Paste an example of the style you want. AI copies a format better than a description."),
            ("Set the length", "Say \"5 bullet points, under 100 words.\" No more walls of text."),
            ("Make it check itself", "Follow up with \"What's wrong with your answer? Fix it.\" The second draft is better."),
        ], "Which prompt will you try?", "The prompt formula",
            ["Role: who should it be?", "Questions: let it ask first", "Example: show the style",
             "Format: length and shape", "Review: make it fix itself"]),
        _c("Keyboard shortcuts that save you hours", "Number 2 is a lifesaver", [
            ("Reopen a closed tab", "Ctrl+Shift+T (Cmd+Shift+T on Mac) brings back the tab you just closed."),
            ("Paste without the formatting", "Ctrl+Shift+V pastes plain text in Chrome, Google Docs and many other apps."),
            ("Screenshot part of the screen", "Windows: Win+Shift+S. Mac: Cmd+Shift+4, then drag over the area."),
            ("Jump between windows", "Alt+Tab on Windows, Cmd+Tab on Mac. Keep holding and tap to pick."),
            ("Find anything on a page", "Ctrl+F (Cmd+F on Mac) searches the page you're reading for any word."),
        ], "Which shortcut did you need?", "Shortcut cheat sheet",
            ["Ctrl/Cmd+Shift+T: reopen tab", "Ctrl+Shift+V: plain paste", "Win+Shift+S / Cmd+Shift+4: snip",
             "Alt+Tab / Cmd+Tab: switch", "Ctrl/Cmd+F: find"]),
        _c("5 settings that protect your accounts today", "Takes 10 minutes total", [
            ("Turn on two-step login", "Add it to your email and Instagram first. A stolen password alone won't get in."),
            ("Use a password manager", "One strong master password. It makes a unique password for every site."),
            ("Install updates right away", "Updates patch security holes. Turn on automatic updates and stop pressing Later."),
            ("Limit location access", "In your privacy settings, set apps to \"While using\" instead of \"Always\"."),
            ("Delete apps you don't use", "Fewer apps means fewer permissions. Remove mic and camera access you don't recognise."),
        ], "How many do you have on?", "Security checklist"),
    ],
    "money and life hacks": [
        _c("The simplest budget rule for every paycheck", "It's called 50/30/20", [
            ("50% for needs", "Rent, groceries, bills and minimum debt payments: the things you can't skip."),
            ("30% for wants", "Eating out, shopping, streaming, trips. Fun is planned, so no guilt."),
            ("20% for your future", "Savings, emergency fund and extra debt payments. Pay this part first."),
            ("Automate it on payday", "Set an automatic transfer so the 20% moves before you can spend it."),
            ("Adjust, don't quit", "High rent? Try 60/20/20. The rule is a starting point, not a law."),
        ], "What percent do you save?", "Payday checklist",
            ["Paycheck lands", "20% moves to savings automatically", "Bills paid from the 50%",
             "Spend the 30% guilt-free", "Check it once a month"]),
        _c("You're probably paying for things you forgot", "Find them in 10 minutes", [
            ("Search your bank app", "Scroll the last 2 months and list every charge that repeats."),
            ("Check app store subscriptions", "iPhone: Settings, your name, Subscriptions. Android: Play Store, Payments & subscriptions."),
            ("Cancel the 'maybe' ones", "Didn't use it in the last 30 days? Cancel. You can always rejoin."),
            ("Ask for a better price", "Before you cancel, some services offer a discount to keep you."),
            ("Set free-trial reminders", "Starting a trial? Put a reminder in your calendar 2 days before it ends."),
        ], "How many did you find?", "Subscription clean-up"),
        _c("Grocery habits that quietly cut your bill", "No coupons needed", [
            ("Never shop hungry", "Hungry shoppers grab more snacks and extras. Eat something first."),
            ("Shop with a list", "Plan 5 meals, list the ingredients, and buy only what's on it."),
            ("Read the unit price", "The small price per kg or per 100 g on the shelf label shows the real deal."),
            ("Look up and down", "Pricier brands often sit at eye level. Cheaper options are often higher or lower."),
            ("Try the store brand", "Store brands are often very similar for less money. Test one item a week."),
        ], "What's your best grocery hack?", "Before you shop"),
    ],
    "motivation": [
        _c("Small habits that quietly change your life", "Start with slide 1 today", [
            ("Make it 2 minutes", "Start any habit with a 2-minute version. Read one page. Do one push-up."),
            ("Never miss twice", "Missing one day is normal. Missing two starts a habit of quitting."),
            ("Stack it on an old habit", "\"After my morning coffee, I write 3 lines.\" Link the new to the old."),
            ("Make it easy to see", "Book on your pillow, shoes by the door. Easy to see, easy to do."),
            ("Track it with an X", "Mark each day on a calendar. Then don't break the chain."),
        ], "Which habit are you starting?", "Habit rules"),
        _c("Discipline is a skill. Here's how to train it", "No motivation required", [
            ("Decide the night before", "Write tomorrow's 3 tasks tonight. Mornings are for doing, not deciding."),
            ("Do the hard thing first", "Spend your freshest focus on the task you're dreading."),
            ("Remove the temptation", "Phone in another room while you work. Less willpower needed."),
            ("Shrink the goal", "Can't do an hour? Do 10 minutes. Starting is the hardest part."),
            ("Keep small promises", "Every promise you keep to yourself builds trust in yourself."),
        ], "What's your goal this week?", "Daily discipline"),
        _c("Read this when you feel behind in life", "Save it for a hard day", [
            ("Everyone's timeline is different", "Comparing your chapter 1 to someone's chapter 20 isn't fair to you."),
            ("Progress is slow, then fast", "Results compound. Most of the work happens before anyone sees it."),
            ("Ten pages a day", "That's over 3,600 pages a year, roughly a dozen books."),
            ("You only need the next step", "Not the whole plan. Just the next small action."),
            ("Rest is part of the work", "Breaks and sleep aren't laziness. They're how you keep going."),
        ], "Who needs to read this?", "Remember this"),
    ],
}
