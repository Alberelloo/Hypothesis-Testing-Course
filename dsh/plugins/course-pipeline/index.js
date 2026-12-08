/**
 * @local/course-pipeline — Host-плагин пайплайна курса «Дизайн и анализ экспериментов».
 *
 * Регистрирует:
 * - навык `course-pipeline` — регламент задачи: спека → код → тесты → ревью → DoD;
 * - инструмент `course_cycle` — один круг пайплайна четырьмя ролями
 *   (архитектор, кодер, тестер, ревьюер) через workflow-движок пресета;
 * - инструмент `course_checks` — быстрые проверки репозитория (сборка сайта, тесты, статус).
 *
 * Композиция и API повторяют @local/developer-team: инструмент монтируется в той же
 * isolate-группе, что и workflowEngine (см. cordis.patch.yml бандла).
 */
import { existsSync, mkdirSync, readFileSync, writeFileSync, readdirSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

export const inject = ['tools', 'skills']

const here = dirname(fileURLToPath(import.meta.url))

function asset(name) {
  return readFileSync(join(here, 'assets', name), 'utf8')
}

const SKILL_CONTENT = asset('skill.md')
const ARCHITECT_TEMPLATE = asset('architect.md')
const CODER_TEMPLATE = asset('coder.md')
const TESTER_TEMPLATE = asset('tester.md')
const REVIEWER_TEMPLATE = asset('reviewer.md')
const CYCLE_SCRIPT = asset('cycle.js')

const DEFAULT_MAX_ROUNDS = 3

const ARCHITECT_SCHEMA = {
  type: 'object',
  properties: {
    ok: { type: 'boolean' },
    specPath: { type: 'string' },
    summary: { type: 'string' },
    invariants: { type: 'array', items: { type: 'string' } },
    scope: { type: 'array', items: { type: 'string' } },
    forbidden: { type: 'array', items: { type: 'string' } },
    questions: { type: 'array', items: { type: 'string' } },
  },
  required: ['ok', 'specPath', 'summary'],
  additionalProperties: false,
}

const CODER_SCHEMA = {
  type: 'object',
  properties: {
    ok: { type: 'boolean' },
    commit: { type: 'string' },
    files: { type: 'array', items: { type: 'string' } },
    checks: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          name: { type: 'string' },
          ok: { type: 'boolean' },
          detail: { type: 'string' },
        },
        required: ['name', 'ok'],
        additionalProperties: false,
      },
    },
    notes: { type: 'string' },
    failed: { type: 'array', items: { type: 'string' } },
  },
  required: ['ok', 'files'],
  additionalProperties: false,
}

const TESTER_SCHEMA = {
  type: 'object',
  properties: {
    allPass: { type: 'boolean' },
    covered: { type: 'integer' },
    total: { type: 'integer' },
    reportPath: { type: 'string' },
    invariants: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          id: { type: 'string' },
          test: { type: 'string' },
          status: { type: 'string', enum: ['pass', 'fail', 'uncovered'] },
          log: { type: 'string' },
        },
        required: ['id', 'status'],
        additionalProperties: false,
      },
    },
    notes: { type: 'string' },
  },
  required: ['allPass', 'reportPath'],
  additionalProperties: false,
}

const REVIEWER_SCHEMA = {
  type: 'object',
  properties: {
    verdict: { type: 'string', enum: ['pass', 'fix', 'escalate'] },
    reasons: { type: 'array', items: { type: 'string' } },
    fixes: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          invariant: { type: 'string' },
          rootCause: { type: 'string', enum: ['implementation', 'spec', 'test', 'environment'] },
          file: { type: 'string' },
          action: { type: 'string' },
        },
        required: ['rootCause', 'action'],
        additionalProperties: false,
      },
    },
    reportPath: { type: 'string' },
    doneWell: { type: 'string' },
  },
  required: ['verdict', 'reasons'],
  additionalProperties: false,
}

function fill(template, vars) {
  return String(template).replace(/\{\{([A-Z0-9_]+)\}\}/g, (_, key) =>
    vars[key] !== undefined ? String(vars[key]) : '',
  )
}

function readSettings(config) {
  const cfg = config && typeof config === 'object' ? config : {}
  const roles = cfg.roles && typeof cfg.roles === 'object' ? cfg.roles : {}
  const maxRounds = Number.isInteger(cfg.maxRounds) && cfg.maxRounds > 0 ? cfg.maxRounds : DEFAULT_MAX_ROUNDS
  return { roles, maxRounds }
}

function listSpecs(inputSpecs, task) {
  if (Array.isArray(inputSpecs) && inputSpecs.length) return inputSpecs.join('\n- ')
  const out = []
  for (const dir of ['specs', 'docs/decisions']) {
    if (!existsSync(dir)) continue
    try {
      for (const name of readdirSync(dir)) out.push(join(dir, name).replace(/\\/g, '/'))
    } catch {
      /* каталог недоступен — не критично */
    }
  }
  const spec = 'specs/' + task + '.md'
  const picked = out.filter((p) => p.includes(task) || p.endsWith('.md'))
  return (picked.length ? picked : out).slice(0, 40).join('\n- ') || '(нет файлов спек)'
}

function buildCourseCycleTool(ctx, config) {
  const settings = readSettings(config)

  return {
    name: 'course_cycle',
    description:
      'Один круг агентного пайплайна курса: архитектор пишет спеку, кодер реализует, тестер ' +
      'проверяет инварианты, ревьюер выносит PASS/FAIL. Возвращает JSON: verdict ' +
      '(pass|fix|escalate), spec, coder, tester, reviewer и пути к отчётам. ' +
      'Вызывай после того, как выбран номер задачи из IMPROVEMENT-BACKLOG.md. ' +
      'dryRun=true вернёт промпты и схемы ролей без запуска агентов.',
    parameters: {
      type: 'object',
      properties: {
        task: {
          type: 'string',
          description: 'ID задачи из IMPROVEMENT-BACKLOG.md, например B33 или Q31.',
        },
        spec: {
          type: 'string',
          description: 'Путь к спеке. По умолчанию specs/<task>.md.',
        },
        mode: {
          type: 'string',
          enum: ['full', 'spec', 'verify'],
          description:
            'full — весь круг; spec — только архитектор; verify — кодер+тестер+ревьюер по готовой спеке.',
        },
        round: { type: 'integer', description: 'Номер круга, начиная с 1. Не больше maxRounds.' },
        focus: {
          type: 'string',
          description: 'На что обратить внимание в этом круге: конкретные инварианты, места, риски.',
        },
        testCommand: {
          type: 'string',
          description: 'Команда тестов, если она уже известна (например .venv-tests/bin/pytest tests/).',
        },
        dryRun: { type: 'boolean', description: 'Вернуть промпты и схемы без запуска агентов.' },
      },
      required: ['task'],
    },
    timeoutMs: 90 * 60 * 1000,
    isConcurrencySafe: () => false,
    output: {
      schema: { type: 'string' },
      render(_args, value) {
        return [{ type: 'text', text: typeof value === 'string' ? value : JSON.stringify(value, null, 2) }]
      },
    },
    async execute(args, exec) {
      const input = args && typeof args === 'object' ? args : {}
      const task = String(input.task ?? '').trim()
      if (!task) return 'Укажи task — ID задачи из IMPROVEMENT-BACKLOG.md (например B33).'

      const round = Number.isInteger(input.round) && input.round > 0 ? input.round : 1
      if (round > settings.maxRounds) {
        return (
          'Раунд ' + round + ' превышает лимит maxRounds=' + settings.maxRounds + '. ' +
          'Покажи пользователю накопленный отчёт и честно назови незакрытые пункты вместо нового круга.'
        )
      }

      const mode = ['full', 'spec', 'verify'].includes(input.mode) ? input.mode : 'full'
      const specPath = String(input.spec ?? 'specs/' + task + '.md').replace(/\\/g, '/')
      const focus = input.focus ? String(input.focus) : ''
      const testCommand =
        input.testCommand
          ? 'Команда тестов, заданная человеком (предпочитай её): `' + String(input.testCommand) + '`'
          : 'Единая команда тестов не задана — найди её в CLAUDE.md §8 и README тестов.'
      const specDir = dirname(specPath)

      const architectPrompt = fill(ARCHITECT_TEMPLATE, {
        TASK: task,
        SPEC: specPath,
        FOCUS: focus ? 'Особое внимание: ' + focus : '',
      })
      const coderPrompt = fill(CODER_TEMPLATE, {
        TASK: task,
        SPEC: specPath,
        FOCUS: focus ? 'Особое внимание: ' + focus : '',
      })
      const testerPrompt = fill(TESTER_TEMPLATE, {
        TASK: task,
        SPEC: specPath,
        TEST_COMMAND: testCommand,
        FOCUS: focus ? 'Особое внимание: ' + focus : '',
      })
      const reviewerPrompt = fill(REVIEWER_TEMPLATE, {
        TASK: task,
        SPEC: specPath,
        FOCUS: focus ? 'Особое внимание: ' + focus : '',
      })

      const workflowArgs = {
        task,
        round,
        mode,
        specPath,
        specDir,
        focus,
        architectPrompt,
        architectSchema: ARCHITECT_SCHEMA,
        coderPrompt,
        coderSchema: CODER_SCHEMA,
        testerPrompt,
        testerSchema: TESTER_SCHEMA,
        reviewerPrompt,
        reviewerSchema: REVIEWER_SCHEMA,
        roles: settings.roles,
        maxRounds: settings.maxRounds,
      }

      if (input.dryRun === true) {
        return JSON.stringify(
          {
            task,
            round,
            mode,
            specPath,
            roles: settings.roles,
            note: 'Промпты ролей и схемы ответов. Запусти через workflow или вручную субагентами.',
            prompts: { architect: architectPrompt, coder: coderPrompt, tester: testerPrompt, reviewer: reviewerPrompt },
            schemas: {
              architect: ARCHITECT_SCHEMA,
              coder: CODER_SCHEMA,
              tester: TESTER_SCHEMA,
              reviewer: REVIEWER_SCHEMA,
            },
          },
          null,
          2,
        )
      }

      if (!exec.agent) return 'course_cycle требует вызывающего агента (exec.agent отсутствует).'

      const engine = ctx.get('workflowEngine')
      if (!engine) {
        return (
          'workflowEngine недоступен в этом пресете, поэтому круг нельзя запустить автоматически. ' +
          'Вызови course_cycle с dryRun: true, возьми промпты и запусти их через subagent.'
        )
      }

      const meta = {
        name: 'course-pipeline-cycle',
        description: 'Круг пайплайна по задаче «' + task + '» (раунд ' + round + ')',
        phases: [
          { title: 'Спека', detail: 'Архитектор пишет specs/<id>.md с инвариантами' },
          { title: 'Реализация', detail: 'Кодер реализует спеку и фиксирует коммит' },
          { title: 'Тесты', detail: 'Тестер пишет тесты на инварианты и прогоняет набор' },
          { title: 'Ревью', detail: 'Ревьюер выносит PASS/FAIL с причинами' },
        ],
      }

      let run
      try {
        run = engine.start({ script: CYCLE_SCRIPT, meta, args: workflowArgs, parent: exec.agent, signal: exec.signal })
      } catch (error) {
        return 'Не удалось запустить круг: ' + (error && error.message ? error.message : String(error))
      }

      try {
        const result = await run.result
        if (!result || result.stopReason !== 'completed') {
          const reason = result && result.stopReason ? result.stopReason : 'unknown'
          return 'Круг не завершён: ' + reason + (result && result.error ? ' — ' + result.error : '') + '. Проверь логи и повтори.'
        }
        const report = result.value && typeof result.value === 'object' ? result.value : { verdict: 'escalate' }
        const reportPath = saveReport(ctx, exec, task, round, report)
        return JSON.stringify({ ...report, task, round, reportPath }, null, 2)
      } catch (error) {
        return 'Круг завершился ошибкой: ' + (error && error.message ? error.message : String(error))
      } finally {
        try {
          await run.dispose()
        } catch {
          /* ошибка очистки не должна скрывать отчёт */
        }
      }
    },
  }
}

function saveReport(ctx, exec, task, round, report) {
  const dir = 'reports/cycles'
  try {
    mkdirSync(dir, { recursive: true })
    const path = join(dir, task + '-round-' + round + '.json')
    writeFileSync(path, JSON.stringify(report, null, 2), 'utf8')
    return path.replace(/\\/g, '/')
  } catch {
    return ''
  }
}

function buildCourseChecksTool() {
  return {
    name: 'course_checks',
    description:
      'Быстрые проверки репозитория курса: сборка сайта, число занятий, быстрый набор тестов, ' +
      'текущий статус задачи. Возвращает JSON со статусами; долгие прогоны — по флагу slow.',
    parameters: {
      type: 'object',
      properties: {
        build: { type: 'boolean', description: 'Запустить python site/build_site.py (по умолчанию да).' },
        tests: {
          type: 'string',
          enum: ['none', 'fast', 'slow'],
          description: 'Тесты: none, fast (-m "not slow"), slow (по одному долго).',
        },
        task: { type: 'string', description: 'ID задачи: показать статус в PROGRESS и список спек.' },
      },
    },
    timeoutMs: 45 * 60 * 1000,
    isConcurrencySafe: () => false,
    output: {
      schema: { type: 'string' },
      render(_args, value) {
        return [{ type: 'text', text: typeof value === 'string' ? value : JSON.stringify(value, null, 2) }]
      },
    },
    async execute(args, exec) {
      const input = args && typeof args === 'object' ? args : {}
      const out = { build: null, tests: null, task: input.task ?? null, specs: [], notes: [] }
      const shell = (cmd, timeoutMs) =>
        ctxShell(exec, cmd, timeoutMs)

      if (input.build !== false) {
        const r = await shell('python site/build_site.py', 10 * 60 * 1000)
        out.build = { code: r.code, tail: r.tail }
      }
      const tests = ['none', 'fast', 'slow'].includes(input.tests) ? input.tests : 'none'
      if (tests === 'fast') {
        const r = await shell('.venv-tests/bin/pytest tests/ -q -m "not slow"', 40 * 60 * 1000)
        out.tests = { mode: 'fast', code: r.code, tail: r.tail }
      } else if (tests === 'slow') {
        out.notes.push('slow-набор: запускай по одному тесту, общий прогон упирается в таймаут')
      }
      const specs = existsSync('specs') ? readdirSync('specs').filter((n) => n.endsWith('.md')) : []
      out.specs = specs.slice(0, 50)
      return JSON.stringify(out, null, 2)
    },
  }
}

async function ctxShell(exec, command, timeoutMs) {
  try {
    if (exec && typeof exec.shell === 'function') {
      const r = await exec.shell(command, { timeoutMs })
      return { code: r && r.code != null ? r.code : 0, tail: r && r.output ? String(r.output).split('\n').slice(-15).join('\n') : '' }
    }
  } catch (error) {
    return { code: 1, tail: String(error && error.message ? error.message : error).slice(-1500) }
  }
  return { code: 1, tail: 'exec.shell недоступен: выполни команду вручную' }
}

export function apply(ctx, config) {
  ctx.effect(() =>
    ctx.skills.register({
      name: 'course-pipeline',
      description:
        'Регламент агентного пайплайна курса: спека с инвариантами → реализация в границах спеки → ' +
        'тесты на каждый инвариант → ревью с PASS/FAIL → документация и Definition of Done.',
      whenToUse:
        'Перед любой задачей из IMPROVEMENT-BACKLOG.md: загрузи регламент и работай по нему через course_cycle.',
      source: 'runtime',
      content: SKILL_CONTENT,
    }),
  )

  ctx.effect(() => ctx.tools.register(buildCourseCycleTool(ctx, config)))
  ctx.effect(() => ctx.tools.register(buildCourseChecksTool()))
}
