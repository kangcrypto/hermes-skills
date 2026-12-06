# Vanilla Quiz Scaffold (HTML + JS + CSS, no build)

Lightweight scaffold for data-driven quizzes that ship as static files. Used for Boss's `Japan-Kaiwa-Quiz` (50 bab Minna, 234 soal) and `Japan-Particle-Quiz` (19 bab partikel, 105 soal). Total ~80 KB per project.

## When to use vs Next.js

Use this scaffold when:
- Boss says "no npm", "tanpa build step", "static aja", "gampang deploy", or "no Vercel just VPS"
- The data is fully static and won't need server-side rendering
- The quiz is the whole app (no separate landing page, no auth, no DB)
- Boss wants to share via simple file copy or GitHub Pages

Use Next.js (`templates/next-app-router-quiz-scaffold/`) when:
- Boss wants type safety with TypeScript across data + UI
- The app will grow beyond a single quiz (dashboard, multiple subjects, server-side personalization)
- Boss explicitly asks for Next.js

## File layout (5 files + README + .gitignore)

```
project-name/
├── index.html      # shell with 3 screens: chapter-select, quiz, result
├── style.css       # design tokens + components
├── app.js          # state machine, scoring, furigana lookup, progress
├── data.js         # quizData = { chapters: [{ questions: [...] }] }
├── readings.js     # kanji → hiragana dict (optional, for furigana feature)
├── .gitignore      # OS / editor / logs
└── README.md       # comprehensive doc for the project
```

## index.html structure

3 screens, only one visible at a time via `class="screen active"`:

```html
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Quiz - Minna no Nihongo</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <div class="container">
        <header>
            <h1>助詞クイズ</h1>
            <p class="subtitle">Japanese Quiz - Based on Minna no Nihongo</p>
        </header>

        <div id="chapter-select" class="screen active">
            <h2>Select Topic</h2>
            <div class="chapter-grid" id="chapter-grid"></div>
        </div>

        <div id="quiz-screen" class="screen">
            <div class="quiz-header">
                <button id="back-btn">← Back</button>
                <span id="chapter-info"></span>
                <span id="score-display"></span>
            </div>
            <div class="question-card">
                <div id="question-number"></div>
                <div id="question-type"></div>
                <div id="question-text"></div>
                <div id="options-container"></div>
                <div id="feedback" class="feedback"></div>
                <button id="next-btn" class="hidden">Next →</button>
            </div>
            <div class="progress-bar"><div id="progress-fill"></div></div>
        </div>

        <div id="result-screen" class="screen">
            <div class="result-card">
                <h2>Quiz Complete!</h2>
                <div class="score-circle"><span id="final-score"></span></div>
                <p id="result-message"></p>
                <button id="retry-btn">Retry Same Topic</button>
                <button id="home-btn">Back to Topics</button>
            </div>
        </div>
    </div>

    <script src="data.js"></script>
    <script src="readings.js"></script>
    <script src="app.js"></script>
</body>
</html>
```

## app.js skeleton (state machine)

```javascript
// State (module-level)
let currentChapter = null;
let currentQuestions = [];
let currentIndex = 0;
let score = 0;
let answered = false;

// DOM references
const screens = {
    chapterSelect: document.getElementById('chapter-select'),
    quiz: document.getElementById('quiz-screen'),
    result: document.getElementById('result-screen')
};
const elements = {
    chapterGrid: document.getElementById('chapter-grid'),
    backBtn: document.getElementById('back-btn'),
    chapterInfo: document.getElementById('chapter-info'),
    scoreDisplay: document.getElementById('score-display'),
    questionNumber: document.getElementById('question-number'),
    questionText: document.getElementById('question-text'),
    optionsContainer: document.getElementById('options-container'),
    feedback: document.getElementById('feedback'),
    nextBtn: document.getElementById('next-btn'),
    progressFill: document.getElementById('progress-fill'),
    finalScore: document.getElementById('final-score'),
    resultMessage: document.getElementById('result-message'),
    retryBtn: document.getElementById('retry-btn'),
    homeBtn: document.getElementById('home-btn'),
    furiganaBtn: document.getElementById('furigana-btn'),
    readingsDisplay: document.getElementById('readings-display')
};

// Screen switching
function showScreen(name) {
    Object.values(screens).forEach(s => s.classList.remove('active'));
    screens[name].classList.add('active');
}

// Render chapter select
function initChapterSelect() {
    elements.chapterGrid.innerHTML = '';
    quizData.chapters.forEach(chapter => {
        const card = document.createElement('div');
        card.className = 'chapter-card';
        card.innerHTML = `
            <div class="chapter-number">${chapter.particle || chapter.id}</div>
            <div class="chapter-label">${chapter.title}</div>
            <div class="chapter-count">${chapter.questions.length} questions</div>
        `;
        card.addEventListener('click', () => startQuiz(chapter));
        elements.chapterGrid.appendChild(card);
    });
}

// Start quiz with random shuffle
function startQuiz(chapter) {
    currentChapter = chapter;
    currentQuestions = [...chapter.questions].sort(() => Math.random() - 0.5);
    currentIndex = 0;
    score = 0;
    answered = false;
    elements.chapterInfo.textContent = chapter.title;
    elements.scoreDisplay.textContent = 'Score: 0';
    showScreen('quiz');
    loadQuestion();
}

// Load a question (handles choice / fill / dialogue variants)
function loadQuestion() {
    answered = false;
    const q = currentQuestions[currentIndex];
    elements.questionNumber.textContent = 'Question ' + (currentIndex + 1) + ' / ' + currentQuestions.length;
    elements.questionText.textContent = q.text;

    elements.optionsContainer.innerHTML = '';
    elements.feedback.className = 'feedback';
    elements.feedback.innerHTML = '';
    elements.nextBtn.classList.add('hidden');

    if (q.type === 'fill') {
        // Render input + submit button
        // (see real app.js for furigana + dialogue variants)
    } else {
        renderOptions(q.options, q.correct);
    }

    elements.progressFill.style.width = (currentIndex / currentQuestions.length * 100) + '%';
}

// Render choice buttons + wire up click handlers
function renderOptions(options, correctIndex) {
    elements.optionsContainer.innerHTML = '';
    options.forEach((opt, idx) => {
        const btn = document.createElement('button');
        btn.className = 'option-btn';
        btn.textContent = opt;
        btn.addEventListener('click', () => checkAnswer(idx, correctIndex, btn));
        elements.optionsContainer.appendChild(btn);
    });
}

// Validate answer + show feedback
function checkAnswer(selected, correct, btnElement) {
    if (answered) return;
    answered = true;
    const isCorrect = selected === correct;
    const correctText = currentQuestions[currentIndex].options[correct];
    const explanation = currentQuestions[currentIndex].explanation || '';

    if (isCorrect) {
        score++;
        btnElement.classList.add('correct');
    } else {
        btnElement.classList.add('wrong');
        document.querySelectorAll('.option-btn')[correct].classList.add('correct');
    }

    elements.scoreDisplay.textContent = 'Score: ' + score;
    showFeedback(isCorrect, correctText, explanation);
    elements.nextBtn.classList.remove('hidden');
}

function showFeedback(isCorrect, correctText, explanation) {
    elements.feedback.className = 'feedback show';
    if (isCorrect) {
        elements.feedback.classList.add('correct');
        elements.feedback.innerHTML = '\u2713 Correct!' +
            (explanation ? '<span class="explanation">' + explanation + '</span>' : '');
    } else {
        elements.feedback.classList.add('wrong');
        let html = '\u2717 Wrong<br><span class="correct-answer">Answer: ' + correctText + '</span>';
        if (explanation) {
            html += '<span class="explanation">' + explanation + '</span>';
        }
        elements.feedback.innerHTML = html;
    }
}

// Next button → next question or result screen
elements.nextBtn.addEventListener('click', () => {
    currentIndex++;
    if (currentIndex < currentQuestions.length) {
        loadQuestion();
    } else {
        showResults();
    }
});

function showResults() {
    const total = currentQuestions.length;
    const percentage = Math.round((score / total) * 100);
    elements.finalScore.textContent = score + '/' + total;
    if (percentage >= 80) {
        elements.resultMessage.textContent = `Excellent! ${percentage}% - Mastered!`;
    } else if (percentage >= 60) {
        elements.resultMessage.textContent = `Good! ${percentage}% - Keep practicing!`;
    } else {
        elements.resultMessage.textContent = `${percentage}% - Review and try again!`;
    }
    showScreen('result');
}

elements.backBtn.addEventListener('click', initChapterSelect);
elements.retryBtn.addEventListener('click', () => startQuiz(currentChapter));
elements.homeBtn.addEventListener('click', initChapterSelect);

// Boot
initChapterSelect();
```

## data.js schema

```javascript
const quizData = {
    chapters: [
        {
            id: 1,
            particle: "は",                  // optional label for chapter card
            title: "Topic Marker",
            reference: "みんなの日本語 第1-3課",
            questions: [
                {
                    type: "choice",          // "choice" | "fill" | "dialogue"
                    text: "Question text in EN/JP",
                    options: ["A", "B", "C", "D"],
                    correct: 1,
                    explanation: "Why this is correct"
                },
                {
                    type: "dialogue",
                    text: "Question setup",
                    dialogue: { A: "Speaker A line", B: "Speaker B line" },
                    options: ["A", "B", "C", "D"],
                    correct: 1,
                    explanation: "..."
                },
                {
                    type: "fill",
                    text: "「____」 is the topic marker",
                    answer: "は",
                    explanation: "..."
                }
            ]
        }
    ]
};
```

## Common pitfalls

### `data.js` line break inside string field breaks everything

If Boss pastes data with `"text: "Some text\nwith newline"` (actual newline inside the string), JS parser errors out hard. Always generate `data.js` programmatically — never manually paste multi-line text into a string field.

### `correct: N` index out of bounds = silent bug

If `correct: 4` but `options` only has 4 entries (indices 0-3), the `correct` is undefined and the quiz shows no "correct answer" highlight. Always validate:
```bash
node -e 'const m={exports:{}}; new Function("module", require("fs").readFileSync("data.js","utf-8") + "\\nmodule.exports = quizData;")(m); const d=m.exports; d.chapters.forEach(c => c.questions.forEach((q,i) => { if (q.type === "choice" && (q.correct < 0 || q.correct >= q.options.length)) console.log(`Bad: ${c.id}.${i} correct=${q.correct} options=${q.options.length}`); }));'
```

### `Math.random()` shuffle is non-reproducible

Boss may want to share a specific quiz order. Add URL-based seed:
```javascript
const params = new URLSearchParams(location.search);
const seed = parseInt(params.get('seed') || Date.now()) % 1000000;
let rng = seed;
function random() {
    rng = (rng * 9301 + 49297) % 233280;
    return rng / 233280;
}
// Then: currentQuestions = [...chapter.questions].sort(() => random() - 0.5);
```

URL becomes `?seed=12345` — shareable.

### Furigana button appears even when no kanji

`findKnownKanji()` should return empty object for all-hiragana text. Always check before showing the button:
```javascript
const knownReadings = findKnownKanji(jpText);
if (Object.keys(knownReadings).length > 0) {
    elements.furiganaBtn.classList.remove('hidden');
}
```

## Verifying end-to-end

```bash
# 1. JS parses without errors
node --check data.js
node --check app.js

# 2. data.js structure valid
node -e '
const fs = require("fs");
const m = { exports: {} };
const code = fs.readFileSync("data.js", "utf-8") + "\nmodule.exports = quizData;";
new Function("module", code)(m);
const d = m.exports;
console.log("Chapters:", d.chapters.length);
console.log("Types:", [...new Set(d.chapters.flatMap(c => c.questions.map(q => q.type)))]);
console.log("Total:", d.chapters.reduce((s,c) => s + c.questions.length, 0));
'

# 3. Start local server (background, with notify_on_complete)
cd <project> && python3 -m http.server <port>

# 4. Curl all files return 200
for f in index.html style.css data.js app.js readings.js; do
  curl -sS http://localhost:<port>/$f -o /dev/null -w "$f HTTP %{http_code} %{size_download}b\n"
done

# 5. Browser navigate + vision check
browser_navigate(url="http://localhost:<port>/")
browser_vision(question="Does the chapter select screen render with all chapter cards?")

# 6. Click into one chapter, verify quiz screen
browser_click(ref=<first_chapter>)
browser_vision(question="Does the quiz screen show question + 4 options + score?")
```

## Deploy options

- **GitHub Pages**: push to `main`, enable Pages in repo settings, URL becomes `https://<owner>.github.io/<repo>/`
- **Vercel**: drag folder to Vercel dashboard or `vercel deploy --prod`
- **Netlify**: drag folder to Netlify drop zone
- **VPS / any static host**: `scp -r ./* user@server:/var/www/quiz/`
- **Local**: `python3 -m http.server` then open browser

No build step needed anywhere. Pure static files.