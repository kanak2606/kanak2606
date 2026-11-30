# README

<!-- README-AUTO-UPDATE:START:readme-auto-update -->
<p align="center">
  <img src="./assets/banner.svg" alt="Kanak Poddar — Building local-first AI agents, MCP workspaces, and automation systems" width="100%" />
</p>

<p align="center">
  <img src="./assets/snapshot.svg" alt="12-Month Activity: 228 contributions, 9 public repositories, JS/TS/Python stack" width="100%" />
</p>

### What Connects the Work

Most of my tools start from a simple frustration: cloud workflows hide state and lock your automation behind someone else's server. My recent public projects focus on **local-first execution**—visual agent pipelines, self-hosted knowledge workspaces, and desktop assistants that run directly on your own machine.

---

### Featured Builds

<table>
  <tr>
    <td width="50%" valign="top">
      <h4><a href="https://github.com/kanak2606/nexusflow">NexusFlow</a></h4>
      <p>Visual AI agent orchestration studio for wiring triggers, background Gemini CLI workers, GitHub-synced skills, and local Chrome/app connectors on one canvas.</p>
      <code>React</code> · <code>Vite</code> · <code>Node.js</code> · <code>Gemini CLI</code>
    </td>
    <td width="50%" valign="top">
      <h4><a href="https://github.com/kanak2606/manifest">Manifest</a></h4>
      <p>Local-first, self-hosted Second Brain &amp; PKM workspace powered by FastAPI, SQLite (WAL/FTS5), Model Context Protocol (MCP), habit tracking, Pomodoro focus, and Termux kiosk display.</p>
      <code>FastAPI</code> · <code>SQLite</code> · <code>MCP</code> · <code>JavaScript</code>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h4><a href="https://github.com/kanak2606/Voice-Assistant">Voice Assistant</a></h4>
      <p>Windows desktop voice assistant built for English speech recognition and spoken responses without heavy cloud dependencies.</p>
      <code>Python</code> · <code>pyttsx3</code> · <code>speech_recognition</code>
    </td>
    <td width="50%" valign="top">
      <h4><a href="https://github.com/kanak2606/Whatsapp-Chatbot-Openai-Twilio">WhatsApp Chatbot</a></h4>
      <p>Conversational WhatsApp bot integrating OpenAI responses with Twilio webhook messaging.</p>
      <code>Python</code> · <code>OpenAI</code> · <code>Twilio</code>
    </td>
  </tr>
</table>

---

### How the Pieces Fit

```mermaid
flowchart LR
  User["Local Machine"] --> NexusFlow["NexusFlow (Agent Studio)"]
  User --> Manifest["Manifest (Second Brain & MCP)"]
  NexusFlow --> CLI["Gemini CLI & Chrome CDP"]
  NexusFlow --> Skills["GitHub SKILL.md Sync"]
  Manifest --> SQLite["SQLite WAL / FTS5"]
```

<details>
<summary><strong>Data &amp; Regression Notebooks (3 repositories)</strong></summary>

- **[Movie Ratings Dataset Analysis](https://github.com/kanak2606/Movie-Ratings-Dataset-Analysis-)** — Imputing missing ratings across 400 movies and 1,097 participants using linear regression models (`Jupyter Notebook`).
- **[Superstore Food Data Analysis](https://github.com/kanak2606/Superstore-Food-Data-Analysis)** — Multi-city food demand forecasting and Tableau visualizations across regions and product categories.
- **[Predicting Steel Item Prices](https://github.com/kanak2606/Predicting-Steel-Item-Prices-A-Regression-Analysis-using-Daily-Offers-Dataset)** — Regression analysis on daily offers pricing data (`Jupyter Notebook`).

</details>

<details>
<summary><strong>Private &amp; Unlisted Activity (Past 12 Months)</strong></summary>

- **215 contributions** across private repositories *(repository names and contents kept private)*.
- **13 public commits** across `nexusflow` and `manifest`.

</details>
<!-- README-AUTO-UPDATE:END:readme-auto-update -->
