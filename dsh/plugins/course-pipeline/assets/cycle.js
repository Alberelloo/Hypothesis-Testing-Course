// Тело workflow-цикла course_cycle. Выполняется движком workflow в изоляции PTC.
// args: task, round, mode, specPath, prompts, schemas, roles {architect,coder,tester,reviewer}.

function inheritedRouteOptions(options) {
  return { label: options.label, phase: options.phase, schema: options.schema }
}

// Явная модель роли может быть не разрешена политикой сессии или недоступна аккаунту.
// Тогда повторяем на модели родителя, чтобы круг не падал целиком.
async function runRole(prompt, options) {
  const explicit = Boolean(options.provider || options.model)
  if (!explicit) return { value: await agent(prompt, options), fallback: false }
  try {
    const first = await agent(prompt, options)
    if (first !== null && first !== undefined) return { value: first, fallback: false }
  } catch (error) {
    log('Явная модель не сработала: ' + (error && error.message ? error.message : String(error)))
  }
  log('Повтор роли на модели родителя')
  return { value: await agent(prompt, inheritedRouteOptions(options)), fallback: true }
}

function roleOptions(role, label, phase, schema) {
  const options = { label, phase, schema }
  const cfg = args.roles && args.roles[role]
  if (cfg && cfg.provider) options.provider = cfg.provider
  if (cfg && cfg.model) options.model = cfg.model
  return options
}

const roleModel = (role) => {
  const cfg = args.roles && args.roles[role]
  return cfg && cfg.model ? cfg.model : '(модель родителя)'
}

const result = {
  task: args.task,
  round: args.round,
  mode: args.mode,
  specPath: args.specPath,
  architect: null,
  coder: null,
  tester: null,
  reviewer: null,
  fallbacks: [],
}

// ---------------------------------------------------------------- 1. Спека
if (args.mode !== 'verify') {
  phase('Спека')
  log('Архитектор пишет спеку ' + args.specPath + ' по задаче ' + args.task)
  const architectRun = await runRole(
    args.architectPrompt,
    roleOptions('architect', 'architect:' + args.task, 'Спека', args.architectSchema),
  )
  result.architect = architectRun.value
  if (architectRun.fallback) result.fallbacks.push('architect')

  if (!result.architect) {
    result.verdict = 'escalate'
    result.stage = 'spec'
    result.error = 'Архитектор не вернул результат: сбой подчинённого агента. Смотри логи шага и повтори.'
    return result
  }
  if (result.architect.ok !== true) {
    result.verdict = 'escalate'
    result.stage = 'spec'
    result.error = 'Архитектор не смог написать спеку: ' + (result.architect.summary || 'причина не указана')
    return result
  }
  if (Array.isArray(result.architect.invariants) && result.architect.invariants.length === 0) {
    log('Внимание: спека без инвариантов — ревьюер обязан это отметить')
  }
  log('Спека готова: ' + args.specPath)
} else {
  phase('Спека')
  log('Режим verify: спека должна уже существовать — ' + args.specPath)
}

// ---------------------------------------------------------------- 2. Реализация
phase('Реализация')
log('Кодер реализует спеку (модель: ' + roleModel('coder') + ')')
const coderRun = await runRole(
  args.coderPrompt,
  roleOptions('coder', 'coder:' + args.task, 'Реализация', args.coderSchema),
)
result.coder = coderRun.value
if (coderRun.fallback) result.fallbacks.push('coder')

if (!result.coder) {
  result.verdict = 'escalate'
  result.stage = 'coder'
  result.error = 'Кодер не вернул результат: сбой подчинённого агента.'
  return result
}
if (result.coder.ok !== true) {
  result.verdict = 'escalate'
  result.stage = 'coder'
  result.error =
    'Кодер не смог реализовать спеку: ' +
    (Array.isArray(result.coder.failed) && result.coder.failed.length
      ? result.coder.failed.join('; ')
      : result.coder.notes || 'причина не указана')
  return result
}
log('Реализация готова, коммит: ' + (result.coder.commit || '(не указан)'))

// ---------------------------------------------------------------- 3. Тесты
phase('Тесты')
log('Тестер проверяет инварианты (модель: ' + roleModel('tester') + ')')
const testerRun = await runRole(
  args.testerPrompt,
  roleOptions('tester', 'tester:' + args.task, 'Тесты', args.testerSchema),
)
result.tester = testerRun.value
if (testerRun.fallback) result.fallbacks.push('tester')

if (!result.tester) {
  result.verdict = 'escalate'
  result.stage = 'tester'
  result.error = 'Тестер не вернул результат: сбой подчинённого агента.'
  return result
}
log(
  'Тесты: покрыто ' +
    (result.tester.covered ?? '?') +
    ' из ' +
    (result.tester.total ?? '?') +
    ', allPass=' +
    String(result.tester.allPass),
)

// ---------------------------------------------------------------- 4. Ревью
phase('Ревью')
log('Ревьюер выносит вердикт (модель: ' + roleModel('reviewer') + ')')
const reviewerRun = await runRole(
  args.reviewerPrompt,
  roleOptions('reviewer', 'reviewer:' + args.task, 'Ревью', args.reviewerSchema),
)
result.reviewer = reviewerRun.value
if (reviewerRun.fallback) result.fallbacks.push('reviewer')

if (!result.reviewer) {
  result.verdict = 'escalate'
  result.stage = 'reviewer'
  result.error = 'Ревьюер не вернул результат: сбой подчинённого агента.'
  return result
}

result.verdict = result.reviewer.verdict || 'fix'
result.stage = 'done'
log('Вердикт круга: ' + result.verdict)
return result
