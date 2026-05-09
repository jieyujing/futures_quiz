[Root Directory](../CLAUDE.md) > **frontend**

# Frontend Module - 期货刷题助手前端

## 模块职责

提供期货刷题助手的用户界面，包括首页 Dashboard、刷题练习页面、题库管理页面。

## 入口和启动

- **入口文件**: `src/main.tsx`
- **启动命令**: `npm run dev`
- **构建命令**: `npm run build`
- **开发端口**: 5173

## 页面路由

使用 HashRouter，路由定义：

| 路径 | 页面文件 | 说明 |
|------|---------|------|
| `/` | `pages/Home.tsx` | Dashboard 统计首页 |
| `/practice` | `pages/Practice.tsx` | 刷题界面 |
| `/bank` | `pages/QuestionBank.tsx` | 题库管理 |

## 核心组件

| 组件 | 文件 | 功能 |
|------|------|------|
| QuestionCard | `components/QuestionCard.tsx` | 题目展示，支持单选/多选/判断 |
| AnswerResult | `components/AnswerResult.tsx` | 答题结果，FSRS 评分按钮 |
| PracticeSummary | `components/PracticeSummary.tsx` | 练习阶段总结 |
| Flashcard | `components/Flashcard.tsx` | FSRS 卡片展示 |

## API 服务

`services/api.ts` - Axios 封装，baseURL 自动检测:

```typescript
baseURL: `http://${window.location.hostname}:8005`
```

API 分组:
- `questionApi`: 题目 CRUD
- `practiceApi`: 刷题相关
- `importApi`: 题库导入

## 技术栈

- React 19.2.4
- TypeScript 5.9.3
- Tailwind CSS 4.2.2
- Vite 8.0.1
- Recharts 3.8.0 (统计图表)
- Lucide React (图标)
- React Router DOM 7.13.2

## 本地存储

- `f_practice_default_subject`: 默认科目持久化

## 关键文件列表

- `src/main.tsx` - React 入口
- `src/App.tsx` - 路由配置
- `src/services/api.ts` - API 封装
- `src/pages/Home.tsx` - Dashboard 页面
- `src/pages/Practice.tsx` - 刷题页面
- `src/components/QuestionCard.tsx` - 题目卡片组件
- `src/components/AnswerResult.tsx` - 答题结果组件
- `package.json` - 依赖配置
- `vite.config.ts` - Vite 配置

## Change Log

- 2026-04-21: 初始化模块文档