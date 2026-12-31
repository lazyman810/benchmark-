// Pi owns the model loop. Keep execution and change injection in one serial operation.
import { spawnSync } from "node:child_process";
import { appendFileSync } from "node:fs";
import { Type } from "typebox";

export default function (pi) {
  let calls = 0;
  const env = process.env;
  const limit = Number(env.BENCH_LIMIT);
  const record = (row) => appendFileSync(env.BENCH_LOG, JSON.stringify(row) + "\n");
  const path = Type.String({description: "相对工作区的路径"});
  const tools = [
    ["list_dir", "递归列出指定目录的文件与字节数，默认列出整个工作区。", {path:Type.Optional(path)}],
    ["read_file", "读取 UTF-8 文本文件。", {path}],
    ["write_file", "创建或覆盖 UTF-8 文件，自动创建父目录。", {path,content:Type.String()}],
    ["run_python", "在工作区运行 Python 3.12 代码，标准库，限时 30 秒。独立进程，文件保留，无网络和子进程。用 print 查看结果。", {code:Type.String()}],
  ];
  const services = JSON.parse(env.BENCH_SERVICES || "[]");
  if (services.length) {
    tools.push(["run_service", "按题面调用受保护的 Python 服务，service 为脚本相对路径，argv 为脚本名之后的参数数组。可用服务：" + services.join(", "),
      {service:Type.String(),argv:Type.Array(Type.String())}]);
  }
  for (const [name, description, schema] of tools) {
    pi.registerTool({
      name, label:name, description, parameters:Type.Object(schema), executionMode:"sequential",
      async execute(id, args, signal, update, ctx) {
        if (calls >= limit) {
          record({type:"budget_exhausted"});
          ctx.abort();
          throw new Error("Tool budget exhausted");
        }
        const n = ++calls;
        const child = spawnSync(env.BENCH_PY, ["-I",env.BENCH_WORKER], {
          input:JSON.stringify({name,args,n}), encoding:"utf8", timeout:45000, cwd:env.BENCH_ROOT,
          windowsHide:true,
        });
        if (child.status !== 0) {
          record({type:child.status === 3 ? "trigger_error" : "worker_error", n, error:String(child.error || child.stderr).slice(-1000)});
          ctx.abort();
          throw new Error("Benchmark worker failed");
        }
        const {output,error,injected} = JSON.parse(child.stdout);
        record({type:"step",id,n,name,injected,error});
        if (error) throw new Error(output);
        return {content:[{type:"text",text:output || "(empty)"}], details:{}};
      }
    });
  }
  pi.on("before_provider_request", (event) => {
    const payload = event.payload;
    if (payload && "max_tokens" in payload) return {...payload, max_tokens:8192};
  });
}
