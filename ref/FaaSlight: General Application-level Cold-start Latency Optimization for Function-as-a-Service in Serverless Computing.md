这篇论文《FaaSlight: General Application-level Cold-start Latency Optimization for Function-as-a-Service in Serverless Computing》提出了一种面向无服务器计算中FaaS应用的**冷启动延迟优化方法**。以下是对其**方法论、瘦身条件、瘦身指标、实验内容、实验指标、Benchmark、Baseline**的系统总结：

---

## 一、方法论（Methodology）

### 核心理念：
**只加载必要代码（Indispensable Code）**，将非必要代码（Optional Code）按需加载，从而减少冷启动时的代码加载延迟。

### 主要步骤：

1. **测量分析（Measurement Study）**  
   发现在AWS Lambda上，冷启动延迟中**代码加载阶段**占比高达46.24%，是主要瓶颈。

2. **程序分析（Program Analyzer）**  
   - 识别应用的入口（如Serverless函数、模块初始化函数、语言特定函数如Python的magic函数、JavaScript的回调函数）。
   - 构建**函数级调用图**，基于类层次分析（CHA）识别从入口可达的**Indispensable函数**。
   - 其余函数标记为**Optional函数**。

3. **代码生成（Code Generator）**  
   - 将Optional函数分离，压缩为轻量级文件。
   - 原始函数体被替换为极简的**按需加载代码**（如2行代码）。
   - 运行时首次调用Optional函数时，从轻量级文件中加载并执行。

---

## 二、瘦身条件（Optimization Conditions / Prerequisites）

- **语言与平台无关性**：方法设计上不依赖底层操作系统或虚拟机，支持Python和JavaScript，兼容AWS Lambda和Google Cloud Functions。
- **无需开发者介入**：自动化处理，开发者无感知。
- **保证正确性**：不删除Optional代码，而是按需加载，避免误删导致运行时错误。

---

## 三、瘦身指标（Optimization Metrics）

| 指标 | 说明 |
|------|------|
| **代码大小（Size）** | 应用包大小（MB） |
| **函数数量（FC）** | 应用中的函数个数 |
| **代码行数（LoC）** | 可执行代码行数（不含注释） |

通过这三项指标的减少来间接衡量“瘦身”效果。

---

## 四、实验内容（Experiments）

### 实验目标（RQs）：
- **RQ1**：代码减少效果
- **RQ2**：冷启动性能提升
- **RQ3**：对热启动性能的影响
- **RQ4**：按需加载机制的额外开销
- **RQ5**：与现有工具（Vulture）的比较
- **RQ6**：通用性（不同语言、平台）

### 实验环境：
- 硬件：Intel Xeon 4核，24GB内存，Ubuntu 18.04
- 平台：AWS Lambda（主），Google Cloud Functions（验证通用性）

### 实验指标（Performance Metrics）：
- **准备阶段延迟（Preparation Phase Latency）**
- **加载阶段延迟（Loading Phase Latency）**
- **总响应延迟（Total Response Latency）**
- **运行时内存（Runtime Memory）**
- **计费时长（Billed Duration）**

每个应用运行20次，使用Mann-Whitney U检验和Cohen's d评估显著性。

---

## 五、Benchmark（测试基准）

### Python应用（15个）：
来自GitHub，条件：
- 使用Python
- 代码量 > 20k LoC
- 有明确执行说明
- 非开发工具

示例应用包括：图像处理、机器学习预测、情感分析、BERT问答等。  
平均大小：349.70 MB，平均函数数：45.42k，平均LoC：160.77k。

### JavaScript应用（4个）：
来自“Wonderless”数据集，用于验证语言通用性。

### Google Cloud Functions应用（3个）：
用于验证平台通用性。

---

## 六、Baseline（基线对比）

### 主要对比方法：**Vulture**
- 功能：识别Python中定义但未使用的函数对象
- 局限性：缺乏全局调用图分析，无法识别与业务逻辑无关但被调用的可选函数
- 对比结果：FaaSlight的总响应延迟优化效果是Vulture的 **21.25倍**

### 其他对比：
- **Mixed Method**：Vulture + FaaSlight的Optional File Elimination组件
- **Serverless Optimize Plugin**（JavaScript）：依赖库级别优化，粒度较粗

---

## 七、主要实验结果（Summary）

| 指标 | 优化效果（平均） | 最佳效果 |
|------|----------------|-----------|
| 应用大小 | ↓ 15.18% | ↓ 39.16% |
| 函数数量 | ↓ 55.06% | - |
| 代码行数 | ↓ 58.75% | - |
| 准备阶段延迟 | ↓ 11.72% | ↓ 26.14% |
| 加载阶段延迟 | ↓ 28.78% | ↓ 78.95% |
| 总响应延迟 | ↓ 19.21% | ↓ 42.05% |
| 运行时内存 | ↓ 14.79% | ↓ 58.82% |

- 热启动性能无显著影响
- 按需加载机制开销约100ms（一次性）
- 通用性验证：JavaScript应用和Google Cloud Functions上同样有效

---

如果需要我进一步提炼为PPT、图表、或中文讲解稿，也可以继续告诉我。