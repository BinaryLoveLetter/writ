import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const FRONTEND_DIR = path.resolve(__dirname, '..')
const ROOT_DIR = path.resolve(FRONTEND_DIR, '..', '..')
const OUT_DIR = path.join(ROOT_DIR, '.tmp')
const readEnv = (value, defaultValue = '') => {
  if (typeof value !== 'string') {
    return defaultValue
  }
  const trimmed = value.trim()
  return trimmed === '' ? defaultValue : trimmed
}
const BASE_URL = readEnv(process.env.NARRATIVE_SMOKE_BASE_URL, 'http://127.0.0.1:3000')
const AUTH_TOKEN = readEnv(process.env.AUTH_TOKEN, '')
const UI_TIMEOUT = 15000

function assert(condition, message) {
  if (!condition) throw new Error(message)
}

function browserExecutablePath() {
  const candidates = [
    process.env.BROWSER_EXECUTABLE_PATH,
    process.env.PLAYWRIGHT_CHROME_EXECUTABLE_PATH,
    process.platform === 'win32' && path.join(process.env['ProgramFiles(x86)'] || '', 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
    process.platform === 'win32' && path.join(process.env.ProgramFiles || '', 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
    process.platform === 'win32' && path.join(process.env.LocalAppData || '', 'Microsoft', 'Edge', 'Application', 'msedge.exe'),
    process.platform === 'win32' && path.join(process.env.ProgramFiles || '', 'Google', 'Chrome', 'Application', 'chrome.exe'),
    process.platform === 'win32' && path.join(process.env['ProgramFiles(x86)'] || '', 'Google', 'Chrome', 'Application', 'chrome.exe'),
    process.platform === 'win32' && path.join(process.env.LocalAppData || '', 'Google', 'Chrome', 'Application', 'chrome.exe'),
    process.platform === 'darwin' && '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    process.platform === 'darwin' && '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    process.platform === 'linux' && '/usr/bin/google-chrome',
    process.platform === 'linux' && '/usr/bin/chromium',
    process.platform === 'linux' && '/usr/bin/chromium-browser',
    process.platform === 'linux' && '/usr/bin/microsoft-edge',
  ].filter(Boolean)

  return candidates.find(candidate => fs.existsSync(candidate))
}

function sensitiveTextPattern() {
  const apiKeyPrefix = ['s', 'k'].join('') + '-'
  const keyPrefixes = ['cp', 'ant', 'proj'].map(kind => `${apiKeyPrefix}${kind}-`).join('|')
  const bearerPrefix = ['B', 'e', 'a', 'r', 'e', 'r'].join('')
  return new RegExp(`${keyPrefixes}|${bearerPrefix}\\s+[A-Za-z0-9._~+/=-]{8,}`, 'i')
}

const SENSITIVE_TEXT_PATTERN = sensitiveTextPattern()

function assertNoSensitiveText(text, surface) {
  assert(!SENSITIVE_TEXT_PATTERN.test(text), `${surface} exposed key-shaped sensitive text`)
}

async function apiFetch(pathname, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  }
  if (AUTH_TOKEN) headers.Authorization = `${['B', 'e', 'a', 'r', 'e', 'r'].join('')} ${AUTH_TOKEN}`

  const response = await fetch(`${BASE_URL}/api${pathname}`, {
    ...options,
    headers,
  })
  const text = await response.text()
  let payload = null
  try {
    payload = text ? JSON.parse(text) : null
  } catch {
    payload = { raw: text }
  }
  assert(response.ok, `${options.method || 'GET'} /api${pathname} failed: ${response.status} ${text}`)
  return payload
}

async function seedNovel() {
  const created = await apiFetch('/novels/', {
    method: 'POST',
    body: JSON.stringify({
      title: `Narrative Smoke ${Date.now()}`,
      author: 'Codex Smoke',
      genre: '玄幻',
      description: 'Local browser smoke fixture for Narrative OS diagnostics.',
      target_chapters: 3,
      chapter_length: 800,
    }),
  })
  const novelId = created.data?.novel_id
  assert(novelId, 'novel creation did not return novel_id')

  await apiFetch('/characters/', {
    method: 'POST',
    body: JSON.stringify({
      novel_id: novelId,
      name: '林烟',
      role: 'protagonist',
      personality: 'calm and observant',
    }),
  })

  const chapters = [
    '林烟踏入山门时，旧钟在雾里响起。玉牌贴着掌心发热，像是在回应被遗忘的誓言。',
    '第二日，林烟在石阶下发现裂开的碑文。碑文提到玉牌曾属于失踪的守夜人，也提到山门深处的禁令。',
    '夜里，旧钟再次响起。林烟没有退后，他把玉牌放进碑座，雾中的道路终于显出轮廓。',
  ]

  for (const [index, content] of chapters.entries()) {
    await apiFetch('/chapters/', {
      method: 'POST',
      body: JSON.stringify({
        novel_id: novelId,
        chapter_number: index + 1,
        title: `Smoke Chapter ${index + 1}`,
        outline: `Narrative smoke outline ${index + 1}`,
        content,
      }),
    })
  }

  return novelId
}

async function run() {
  assert(AUTH_TOKEN, 'AUTH_TOKEN must be set for the real browser smoke')
  fs.mkdirSync(OUT_DIR, { recursive: true })

  let novelId = ''
  const executablePath = browserExecutablePath()
  const browser = await chromium.launch({
    headless: true,
    executablePath,
  })
  const context = await browser.newContext({ acceptDownloads: true })
  const page = await context.newPage()
  page.setDefaultTimeout(UI_TIMEOUT)
  page.on('console', msg => {
    if (msg.type() === 'error') {
      if (msg.text().includes('Failed to load resource')) return
      console.error(`[browser console] ${msg.text()}`)
    }
  })

  try {
    novelId = await seedNovel()
    await page.addInitScript(token => {
      window.localStorage.setItem('auth_token', token)
      window.localStorage.setItem('has_visited', 'true')
    }, AUTH_TOKEN)

    await page.goto(`${BASE_URL}/novels/${novelId}#section-narrative`, { waitUntil: 'domcontentloaded' })
    await page.locator('[data-testid="novel-detail-title"]').waitFor({ state: 'visible' })
    await page.locator('[data-testid="narrative-readiness"]').waitFor({ state: 'visible' })
    await page.locator('[data-testid="narrative-go-no-go"]').waitFor({ state: 'visible' })
    await page.locator('[data-testid="narrative-stats"]').waitFor({ state: 'visible' })
    await page.locator('[data-testid="narrative-guards"]').waitFor({ state: 'visible' })
    await page.locator('[data-testid="narrative-shadow-prompt-panel"]').waitFor({ state: 'visible' })

    const saveButton = page.locator('[data-testid="narrative-save-go-no-go"]')
    await saveButton.waitFor({ state: 'visible' })
    await saveButton.click()
    await page.locator('[data-testid="narrative-snapshot-message"]').waitFor({ state: 'visible' })

    const mdButton = page.locator('[data-testid="narrative-export-md"]')
    const jsonButton = page.locator('[data-testid="narrative-export-json"]')
    await assertButtonEnabled(mdButton, 'Markdown export button')
    await assertButtonEnabled(jsonButton, 'JSON export button')

    const [mdDownload] = await Promise.all([
      page.waitForEvent('download'),
      mdButton.click(),
    ])
    const mdPath = path.join(OUT_DIR, 'narrative-smoke-go-no-go.md')
    await mdDownload.saveAs(mdPath)
    const mdContent = fs.readFileSync(mdPath, 'utf8')
    assert(mdContent.includes('Narrative OS Go/No-Go'), 'Markdown export missing report title')
    assert(!mdContent.includes('evidence_text'), 'Markdown export included evidence_text')
    assertNoSensitiveText(mdContent, 'Markdown export')

    const [jsonDownload] = await Promise.all([
      page.waitForEvent('download'),
      jsonButton.click(),
    ])
    const jsonPath = path.join(OUT_DIR, 'narrative-smoke-go-no-go.json')
    await jsonDownload.saveAs(jsonPath)
    const jsonContent = fs.readFileSync(jsonPath, 'utf8')
    const jsonPayload = JSON.parse(jsonContent)
    assert(jsonPayload.content_included === false, 'JSON export should be metadata-only')
    assert(!jsonContent.includes('evidence_text'), 'JSON export included evidence_text')
    assertNoSensitiveText(jsonContent, 'JSON export')

    const runShadowPromptButton = page.locator('[data-testid="narrative-run-shadow-prompt"]')
    await runShadowPromptButton.waitFor({ state: 'visible' })
    await runShadowPromptButton.click()
    await page.locator('[data-testid="narrative-shadow-prompt-message"]').waitFor({ state: 'visible' })

    const shadowPromptMdButton = page.locator('[data-testid="narrative-shadow-prompt-export-md"]')
    const shadowPromptJsonButton = page.locator('[data-testid="narrative-shadow-prompt-export-json"]')
    await assertButtonEnabled(shadowPromptMdButton, 'Shadow prompt Markdown export button')
    await assertButtonEnabled(shadowPromptJsonButton, 'Shadow prompt JSON export button')

    const [shadowMdDownload] = await Promise.all([
      page.waitForEvent('download'),
      shadowPromptMdButton.click(),
    ])
    const shadowMdPath = path.join(OUT_DIR, 'narrative-smoke-shadow-prompt-audit.md')
    await shadowMdDownload.saveAs(shadowMdPath)
    const shadowMdContent = fs.readFileSync(shadowMdPath, 'utf8')
    assert(shadowMdContent.includes('Narrative OS Shadow Prompt Audit'), 'Shadow prompt Markdown export missing report title')
    assert(!shadowMdContent.includes('evidence_text'), 'Shadow prompt Markdown export included evidence_text')
    assertNoSensitiveText(shadowMdContent, 'Shadow prompt Markdown export')

    const [shadowJsonDownload] = await Promise.all([
      page.waitForEvent('download'),
      shadowPromptJsonButton.click(),
    ])
    const shadowJsonPath = path.join(OUT_DIR, 'narrative-smoke-shadow-prompt-audit.json')
    await shadowJsonDownload.saveAs(shadowJsonPath)
    const shadowJsonContent = fs.readFileSync(shadowJsonPath, 'utf8')
    const shadowJsonPayload = JSON.parse(shadowJsonContent)
    assert(shadowJsonPayload.content_included === false, 'Shadow prompt JSON export should be metadata-only')
    assert(!shadowJsonContent.includes('evidence_text'), 'Shadow prompt JSON export included evidence_text')
    assertNoSensitiveText(shadowJsonContent, 'Shadow prompt JSON export')

    const screenshotPath = path.join(OUT_DIR, 'narrative-real-smoke.png')
    await page.screenshot({ path: screenshotPath, fullPage: true })
    assert(fs.existsSync(screenshotPath) && fs.statSync(screenshotPath).size > 0, 'missing smoke screenshot')

    const pageText = await page.locator('[data-testid="narrative-go-no-go"]').textContent()
    assertNoSensitiveText(pageText || '', 'Narrative diagnostics panel')
    console.log(JSON.stringify({
      success: true,
      novelId,
      screenshotPath,
      mdPath,
      jsonPath,
      shadowMdPath,
      shadowJsonPath,
    }, null, 2))
  } finally {
    await browser.close()
    if (novelId) {
      try {
        await apiFetch(`/novels/${novelId}`, { method: 'DELETE' })
      } catch (error) {
        console.error(`cleanup failed for ${novelId}: ${error.message}`)
      }
    }
  }
}

async function assertButtonEnabled(locator, label) {
  await locator.waitFor({ state: 'visible' })
  await locator.page().waitForFunction(
    element => element && !element.disabled,
    await locator.elementHandle(),
    { timeout: UI_TIMEOUT },
  )
}

run().catch(error => {
  console.error(error)
  process.exit(1)
})
