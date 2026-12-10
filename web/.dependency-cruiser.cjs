/** 前端结构约束：lib 是纯函数层，views 只能经 api / stores / components / lib 拿数据。 */
module.exports = {
  forbidden: [
    {
      name: "no-circular",
      severity: "error",
      from: {},
      to: { circular: true },
    },
    {
      name: "no-orphans",
      severity: "error",
      from: { orphan: true },
      to: {},
    },
    {
      name: "lib-must-stay-framework-free",
      severity: "error",
      from: { path: "^src/lib" },
      to: { path: "node_modules/(vue|element-plus|pinia|vue-router)" },
    },
    {
      name: "views-go-through-api",
      severity: "error",
      from: { path: "^src/views" },
      to: { pathNot: ["^src/(api|stores|components|lib)", "node_modules"] },
    },
  ],
  options: {
    doNotFollow: { path: "node_modules" },
    tsPreCompilationDeps: true,
    exclude: { path: "node_modules" },
  },
};
