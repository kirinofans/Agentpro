"""
Analyzer Agent
负责 AST 解析、依赖图分析与代码坏味道检测
"""
import ast
from typing import Any, Dict, List
from dataclasses import dataclass
from agents.base import BaseAgent, AgentConfig, AgentType, AgentStatus


@dataclass
class CodeSmell:
    type: str
    location: str
    severity: str
    description: str
    suggestion: str


@dataclass
class DependencyNode:
    file_path: str
    imports: List[str]
    defined_names: List[str]
    used_names: List[str]


class AnalyzerAgent(BaseAgent):
    def __init__(self, config: AgentConfig = None):
        if config is None:
            config = AgentConfig(
                name="Analyzer",
                agent_type=AgentType.ANALYZER,
                system_prompt="你是一个专业的代码分析专家，擅长通过 AST 解析发现代码问题。"
            )
        super().__init__(config)
        self.dependency_graph: Dict[str, DependencyNode] = {}
        self.code_smells: List[CodeSmell] = []

    async def process(self, input_data: Any) -> Dict:
        self.update_status(AgentStatus.RUNNING)
        if isinstance(input_data, str):
            result = await self.analyze_file(input_data)
        elif isinstance(input_data, dict) and "files" in input_data:
            result = await self.analyze_project(input_data["files"])
        else:
            result = {"error": "Invalid input format"}
        self.update_status(AgentStatus.COMPLETED)
        return result

    async def think(self, prompt: str) -> str:
        context = self.get_context()
        full_prompt = f"{context}\n\n分析指令: {prompt}"
        return await self.call_llm(full_prompt)

    async def analyze_file(self, file_path: str) -> Dict[str, Any]:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                source_code = f.read()
            tree = ast.parse(source_code)
            imports = self._extract_imports(tree)
            defined_names = self._extract_defined_names(tree)
            used_names = self._extract_used_names(tree)
            node = DependencyNode(file_path, imports, defined_names, used_names)
            self.dependency_graph[file_path] = node
            smells = self._detect_code_smells(tree, file_path)
            self.code_smells.extend(smells)
            return {
                "file_path": file_path,
                "imports": imports,
                "defined_names": defined_names,
                "used_names": used_names,
                "smells": [s.__dict__ for s in smells],
                "metrics": self._calculate_metrics(tree, source_code)
            }
        except Exception as e:
            return {"file_path": file_path, "error": str(e)}

    async def analyze_project(self, files: List[str]) -> Dict[str, Any]:
        all_results = []
        for file_path in files:
            result = await self.analyze_file(file_path)
            all_results.append(result)
        cross_deps = self._analyze_cross_file_dependencies()
        total_smells = len(self.code_smells)
        high_severity = [s for s in self.code_smells if s.severity == "high"]
        return {
            "files_analyzed": len(files),
            "file_results": all_results,
            "cross_file_dependencies": cross_deps,
            "total_smells": total_smells,
            "high_severity_smells": len(high_severity),
            "smell_summary": {
                s.type: sum(1 for x in self.code_smells if x.type == s.type)
                for s in self.code_smells
            }
        }

    def _extract_imports(self, tree: ast.AST) -> List[str]:
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    imports.append(f"{module}.{alias.name}" if module else alias.name)
        return imports

    def _extract_defined_names(self, tree: ast.AST) -> List[str]:
        names = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                names.append(node.name)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        names.append(target.id)
        return names

    def _extract_used_names(self, tree: ast.AST) -> List[str]:
        return list(set(n.id for n in ast.walk(tree) if isinstance(n, ast.Name)))

    def _detect_code_smells(self, tree: ast.AST, file_path: str) -> List[CodeSmell]:
        smells = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if len(node.body) > 50:
                    smells.append(CodeSmell("long_function", f"{file_path}:{node.lineno}", "medium",
                        f"函数 {node.name} 超过 50 行 ({len(node.body)} 行)", "考虑拆分为更小的函数"))
            if isinstance(node, ast.ClassDef):
                methods = [m for m in node.body if isinstance(m, ast.FunctionDef)]
                if len(methods) > 10:
                    smells.append(CodeSmell("large_class", f"{file_path}:{node.lineno}", "medium",
                        f"类 {node.name} 有 {len(methods)} 个方法", "考虑拆分为更小的类"))
        return smells

    def _calculate_metrics(self, tree: ast.AST, source_code: str) -> Dict:
        lines = source_code.split('\n')
        return {
            "total_lines": len(lines),
            "code_lines": len([l for l in lines if l.strip() and not l.strip().startswith('#')]),
            "functions": sum(1 for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)),
            "classes": sum(1 for n in ast.walk(tree) if isinstance(n, ast.ClassDef)),
        }

    def _analyze_cross_file_dependencies(self) -> List[Dict]:
        dependencies = []
        all_defined = {}
        for path, node in self.dependency_graph.items():
            for name in node.defined_names:
                all_defined[name] = path
        for path, node in self.dependency_graph.items():
            for used in node.used_names:
                if used in all_defined and all_defined[used] != path:
                    dependencies.append({"file": path, "depends_on": all_defined[used], "symbol": used})
        return dependencies

    def get_dependency_graph(self) -> Dict[str, DependencyNode]:
        return self.dependency_graph

    def get_code_smells(self) -> List[CodeSmell]:
        return self.code_smells
