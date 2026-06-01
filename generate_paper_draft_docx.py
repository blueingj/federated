from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt


OUTPUT = "HDA-FedDWC-Prox_论文总体草稿.docx"


def set_normal_style(document):
    style = document.styles["Normal"]
    style.font.name = "Microsoft YaHei"
    style.font.size = Pt(10.5)

    for style_name in ["Title", "Heading 1", "Heading 2", "Heading 3"]:
        style = document.styles[style_name]
        style.font.name = "Microsoft YaHei"


def add_para(document, text):
    p = document.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.add_run(text)
    return p


def add_bullets(document, items):
    for item in items:
        p = document.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(3)
        p.add_run(item)


def add_numbered(document, items):
    for item in items:
        p = document.add_paragraph(style="List Number")
        p.paragraph_format.space_after = Pt(3)
        p.add_run(item)


def add_code(document, text):
    p = document.add_paragraph()
    p.paragraph_format.left_indent = Pt(18)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(9)


def add_why(document, text):
    p = document.add_paragraph()
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run("为什么这样做：")
    run.bold = True
    p.add_run(text)


def build_document():
    doc = Document()
    set_normal_style(doc)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("HDA-FedDWC-Prox 论文总体草稿")
    r.bold = True
    r.font.size = Pt(18)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("面向类别不均衡与异常客户端鲁棒性的动态加权聚类联邦学习方法").italic = True

    doc.add_paragraph()
    doc.add_heading("一、论文一句话总论点", level=1)
    add_para(
        doc,
        "在 IoT 入侵检测场景中，我们提出 HDA-FedDWC-Prox，一种面向 Non-IID、类别不均衡与异常客户端的动态鲁棒联邦学习方法。"
        "该方法结合类别加权本地训练、异质性感知 FedProx、FedDWC-style 动态聚类聚合和异常更新抑制，提高联邦入侵检测模型在真实分布偏移条件下的"
        "稳定性和少数类攻击识别能力，并将 FedDWC 作为强基线进行对比。"
    )

    doc.add_heading("二、推荐题目", level=1)
    add_para(doc, "英文题目：Class-Imbalance and Robustness-Aware Dynamic Federated Learning for MQTT-Based IoT Intrusion Detection")
    add_para(doc, "中文题目：面向类别不均衡与异常客户端鲁棒性的动态联邦 IoT 入侵检测方法")
    add_why(
        doc,
        "题目不再只强调 Non-IID，因为 FedDWC 在 Non-IID accuracy 上已经很强；新题目把重心放到类别不均衡、异常客户端鲁棒性和 MQTT 场景。"
    )

    doc.add_heading("三、摘要草稿", level=1)
    add_para(
        doc,
        "IoT 设备产生的网络流量具有高度分布差异和类别不均衡特征，这使得传统集中式入侵检测方法难以在保护数据隐私的同时获得稳定性能。"
        "联邦学习为多设备协同训练入侵检测模型提供了可行方案，但现有 FedAvg 类方法通常假设客户端数据分布较为一致，在 Non-IID 场景下容易出现客户端漂移，"
        "并且在少数攻击类别上表现不稳定。为解决这些问题，本文提出一种异质性感知动态加权聚类联邦入侵检测方法 HDA-FedDWC-Prox。该方法首先根据客户端类别分布与全局类别分布的差异动态调整 FedProx 约束强度，"
        "以缓解 Non-IID 数据导致的本地更新偏移；其次引入类别加权损失，提高少数类攻击样本的训练贡献；最后在服务端采用 FedDWC-style 动态聚类聚合，并结合更新幅度约束，降低异常客户端更新对全局模型的影响。"
        "我们在 MQTT-IoT-IDS2020 数据集上构建 IID、Dirichlet Non-IID 和异常客户端实验场景，并与集中式 CNN、FedAvg、FedProx、FedDWC 及鲁棒聚合基线进行比较。"
        "实验结果表明，所提方法在 [待填：macro-F1]、[待填：balanced accuracy] 和少数类召回率上优于基线方法，尤其在 Non-IID 和异常客户端条件下表现更稳定。"
        "该研究说明，面向真实 IoT 入侵检测场景的联邦学习方法需要同时考虑数据异质性、类别不均衡和聚合鲁棒性。"
    )
    add_why(
        doc,
        "摘要按照“背景问题 -> 现有不足 -> 本文方法 -> 实验设置 -> 主要结论”的顺序展开。这样写可以让读者先理解为什么需要该方法，再理解方法解决什么问题。"
    )

    doc.add_heading("四、引言草稿", level=1)
    doc.add_heading("4.1 研究背景", level=2)
    add_para(
        doc,
        "随着 IoT 设备在智能家居、工业控制、车联网和边缘计算场景中的广泛部署，网络攻击面显著扩大。IoT 设备通常计算资源有限、安全防护能力弱，"
        "并且会持续产生大量异构网络流量。因此，面向 IoT 环境的入侵检测系统需要能够从多源设备流量中学习攻击模式，同时避免将原始敏感流量集中上传到云端。"
    )
    add_why(doc, "先说明 IoT 入侵检测的重要性，再引出隐私和多客户端限制，为后文使用联邦学习做铺垫。")

    doc.add_heading("4.2 现有方法的问题", level=2)
    add_para(
        doc,
        "传统集中式机器学习和深度学习入侵检测方法通常需要将所有设备流量汇聚到中心服务器进行训练。虽然这种方式可以获得较完整的数据视角，"
        "但在真实 IoT 场景中存在隐私泄露、通信开销和数据合规问题。联邦学习通过让客户端保留本地数据、仅上传模型参数，为隐私保护入侵检测提供了新的解决思路。"
    )
    add_para(
        doc,
        "然而，直接将 FedAvg 应用于 IoT 入侵检测仍然面临三个关键问题。第一，不同 IoT 设备观察到的攻击类型和正常流量比例不同，导致客户端数据呈现 Non-IID 分布。"
        "第二，入侵检测数据通常存在严重类别不均衡，少数攻击类型容易被多数类淹没。第三，联邦学习依赖客户端上传模型更新，如果部分客户端更新异常或受到攻击，"
        "简单平均聚合可能导致全局模型退化。"
    )
    add_why(doc, "这里把论文要解决的问题明确成三个：Non-IID、类别不均衡、异常客户端。后面三个算法模块分别对应这三个问题。")

    doc.add_heading("4.3 本文贡献", level=2)
    add_numbered(doc, [
        "提出一种异质性感知 FedProx 机制，根据客户端标签分布与全局标签分布之间的差异动态调整本地 proximal 约束强度，从而缓解 Non-IID 场景下的客户端漂移。",
        "引入类别加权损失函数，提高少数攻击类别在本地训练中的贡献，降低模型偏向多数类正常流量或高频攻击类型的问题。",
        "设计基于更新幅度的鲁棒聚合权重，并与 median、trimmed mean 或 FedDWC-style 动态加权聚类聚合策略结合，以减弱异常客户端更新对全局模型的影响。",
        "将 FedDWC 加入强基线，对比其在普通 Non-IID accuracy、少数类召回和异常客户端鲁棒性上的表现。",
        "在 MQTT-IoT-IDS2020 数据集上构建 IID、Dirichlet Non-IID、类别不均衡和异常客户端实验场景，并使用 accuracy、macro-F1、balanced accuracy 和逐类 recall 进行系统评估。"
    ])
    add_why(doc, "贡献点必须具体对应方法和实验，不能只写“提出新模型”。")

    doc.add_heading("五、相关工作草稿", level=1)
    doc.add_heading("5.1 IoT 入侵检测", level=2)
    add_para(
        doc,
        "现有 IoT 入侵检测研究通常基于机器学习或深度学习方法，从网络流量特征中学习攻击模式。传统方法如决策树、随机森林、支持向量机和朴素贝叶斯具有较好的可解释性和较低训练成本，"
        "但在复杂攻击模式和大规模流量场景中表达能力有限。深度学习方法，如 CNN、MLP 和循环神经网络，可以自动学习复杂特征组合，在多个入侵检测数据集上取得较好性能。"
        "然而，这些方法大多依赖集中式训练，难以直接适应多设备、隐私受限的 IoT 场景。"
    )
    add_why(doc, "承认已有 IDS 方法有效，再指出它们的边界是集中式训练和隐私限制。")

    doc.add_heading("5.2 联邦学习入侵检测", level=2)
    add_para(
        doc,
        "联邦学习允许多个客户端在不共享原始数据的情况下协同训练模型，因此被用于医疗、金融和网络安全等隐私敏感场景。在入侵检测中，FedAvg 是最常用的基础算法，"
        "它通过加权平均客户端模型参数更新全局模型。但是，FedAvg 在客户端数据分布差异较大时容易出现性能下降。FedProx 通过在本地目标函数中加入 proximal 项，"
        "限制本地模型偏离全局模型，从而缓解系统异质性和统计异质性带来的影响。"
    )
    add_why(doc, "把 FedAvg 作为基础基线，把 FedProx 作为直接相关强基线，为后文动态 FedProx 创新做铺垫。")

    doc.add_heading("5.3 动态加权聚类联邦学习与 FedDWC", level=2)
    add_para(
        doc,
        "FedDWC 类方法通过客户端聚类和动态权重分配，在 Non-IID IoT 检测任务上已经取得较高准确率。因此，本文不能简单声称现有方法无法处理 Non-IID，"
        "而应将 FedDWC 作为强基线，进一步考察其在多分类 MQTT 流量、严重类别不均衡、少数类攻击召回和异常客户端条件下的表现。"
    )
    add_para(
        doc,
        "本文与 FedDWC 的区别在于：FedDWC 主要强调动态聚合权重和客户端聚类，而本文进一步将类别加权损失、异质性感知 FedProx 约束和异常更新幅度抑制统一到入侵检测联邦训练过程中。"
    )
    add_why(doc, "加入 FedDWC 后，论文定位更稳：不是忽略强方法，而是在更难的指标和场景下扩展它。")

    doc.add_heading("5.4 Non-IID、类别不均衡与鲁棒聚合", level=2)
    add_para(
        doc,
        "真实 IoT 客户端往往只观察到局部流量模式，例如某些设备主要产生正常流量，而另一些设备可能更频繁遭受特定攻击。这种标签偏移会导致不同客户端更新方向不一致。"
        "与此同时，入侵检测数据中的少数攻击类别样本较少，模型训练容易偏向多数类，导致少数类召回率较低。除了数据异质性外，联邦学习还可能受到异常客户端或恶意客户端影响，"
        "简单平均聚合无法区分正常更新和异常更新。"
    )
    add_para(
        doc,
        "已有研究分别从 Non-IID 优化、动态加权聚合、类别重加权和鲁棒聚合角度处理这些问题，但在 IoT 入侵检测场景中，三者通常没有被统一建模。本文的区别在于，"
        "将客户端标签分布差异、类别不均衡和异常更新幅度同时纳入联邦优化过程，使模型更适合真实 IoT 入侵检测场景。"
    )
    add_why(doc, "这段形成研究空白：不是说别人没做过 FedProx 或鲁棒聚合，而是说这些问题在 IoT IDS 中没有被统一处理。")

    doc.add_heading("六、方法草稿", level=1)
    doc.add_heading("6.1 任务定义", level=2)
    add_para(
        doc,
        "假设有 K 个 IoT 客户端，每个客户端 k 拥有本地数据集 D_k = {(x_i, y_i)}。其中 x_i 表示网络流量特征，y_i 表示攻击类别标签。"
        "所有客户端不能上传原始数据，只能在本地训练模型并向服务器上传模型更新。目标是在保护本地数据隐私的前提下，学习一个全局入侵检测模型 f_w(x) -> y。"
    )
    add_why(doc, "任务定义明确输入、输出和隐私约束，让后续公式有统一符号基础。")

    doc.add_heading("6.2 总体框架", level=2)
    add_numbered(doc, [
        "服务端初始化全局模型 w_t 并下发给客户端。",
        "客户端根据本地数据类别分布计算异质性程度，并使用动态 FedProx 目标进行本地训练。",
        "客户端上传模型更新 Δw_k、样本数 n_k 和类别计数 c_k。",
        "服务端根据样本数、分布异质性和更新幅度计算聚合权重，得到新的全局模型 w_{t+1}。"
    ])
    add_why(doc, "这四步对应一轮联邦训练流程，每一步都与后面的算法模块对应。")

    doc.add_heading("6.3 类别加权本地损失", level=2)
    add_para(doc, "类别权重定义为：α_c = N / (C * N_c)。客户端本地交叉熵损失改为：L_cls = - α_y log p(y | x)。")
    add_why(
        doc,
        "如果某一类样本少，N_c 小，则 α_c 大，少数类错误会产生更大的损失，从而促使模型关注少数攻击类别。"
    )

    doc.add_heading("6.4 异质性感知 FedProx", level=2)
    add_para(
        doc,
        "标准 FedProx 本地目标为：min_w L_k(w) + μ/2 ||w - w_t||²，其中 μ 是固定超参数。本文认为不同客户端的 Non-IID 程度不同，固定 μ 无法区分轻微偏移和严重偏移客户端。"
    )
    add_code(
        doc,
        "p_k = c_k / sum(c_k)\n"
        "p = sum_k c_k / sum_k sum(c_k)\n"
        "h_k = JS(p_k || p)\n"
        "μ_k = μ_0 * (1 + λ h_k)\n"
        "Local objective: min_w L_k(w) + μ_k/2 ||w - w_t||²"
    )
    add_why(
        doc,
        "h_k 越大说明客户端标签分布越偏，越容易把模型拉向局部方向。因此该客户端需要更强的 FedProx 约束。"
        "这是本文算法创新的核心：FedProx 的 μ 不再固定，而是由客户端异质性动态决定。"
    )

    doc.add_heading("6.5 基于更新幅度的鲁棒权重", level=2)
    add_code(
        doc,
        "Δw_k = w_k - w_t\n"
        "r_k = min(1, τ / (||Δw_k|| + ε))"
    )
    add_why(
        doc,
        "如果客户端更新幅度正常，则 r_k = 1；如果更新异常大，则 r_k < 1，服务端会自动降低该客户端影响。"
        "这比直接删除客户端更温和，也更适合真实场景。"
    )

    doc.add_heading("6.6 异质性感知鲁棒聚合", level=2)
    add_code(
        doc,
        "a_k = n_k * exp(-γ h_k) * r_k\n"
        "w_{t+1} = w_t + sum_k (a_k / sum_j a_j) * Δw_k"
    )
    add_why(
        doc,
        "n_k 表示样本量，exp(-γ h_k) 抑制过度偏移客户端，r_k 抑制异常大更新。三者结合后比 FedAvg 只按样本数加权更合理。"
    )

    doc.add_heading("6.7 算法伪代码", level=2)
    add_code(
        doc,
        "Algorithm: HDA-FedDWC-Prox\n\n"
        "Input: K clients, initial model w_0, rounds T, μ_0, λ, γ, τ\n"
        "For each round t = 1 ... T:\n"
        "  Server sends global model w_t to clients\n"
        "  Each client k:\n"
        "    Compute local label distribution p_k\n"
        "    Compute h_k = JS(p_k || p)\n"
        "    Set μ_k = μ_0 * (1 + λ h_k)\n"
        "    Train with class-weighted CE + μ_k/2 ||w - w_t||²\n"
        "    Upload Δw_k, n_k, c_k\n"
        "  Server:\n"
        "    Compute r_k = min(1, τ / (||Δw_k|| + ε))\n"
        "    Compute a_k = n_k * exp(-γ h_k) * r_k\n"
        "    Update w_{t+1} = w_t + Σ_k (a_k / Σ_j a_j) Δw_k\n"
        "Output: global IDS model w_T"
    )

    doc.add_heading("6.8 FedDWC-style 聚合作为本文最终方法的聚合模块", level=2)
    add_para(
        doc,
        "为了公平比较动态聚合类方法，本文实现 FedDWC-style baseline；同时，HDA-FedDWC-Prox 将该聚合作为最终方法的服务端聚合模块。"
        "该模块首先根据客户端模型更新方向对客户端进行聚类；然后在每个簇内根据本地样本量、本地训练性能和异常更新抑制因子计算动态权重；"
        "最后将各簇聚合结果按簇权重合成为全局模型。"
    )
    add_code(
        doc,
        "Client update vector: v_k = flatten(w_k - w_t)\n"
        "Cluster clients by KMeans(v_k)\n"
        "Robust factor: r_k = min(1, τ / (||v_k|| + ε))\n"
        "Within-cluster weight: s_k = n_k * local_acc_k * r_k\n"
        "Cluster model: weighted average by s_k\n"
        "Global model: weighted average of cluster models"
    )
    add_why(
        doc,
        "FedDWC 在 Non-IID accuracy 上很强，因此必须作为强 baseline。本文不是回避它，而是在 FedDWC-style 聚合基础上进一步加入类别加权、动态 FedProx 和异常更新抑制。"
    )

    doc.add_heading("七、实验设计草稿", level=1)
    doc.add_heading("7.1 数据集", level=2)
    add_para(
        doc,
        "主要数据集使用 MQTT-IoT-IDS2020。该数据集包含正常 MQTT 流量和多类攻击流量，如 DoS、bruteforce、malformed、slowite 和 flood。"
        "由于该数据集存在明显类别不均衡，因此适合验证本文方法在少数类攻击识别上的效果。"
    )
    add_why(doc, "数据集与当前项目一致，容易复现实验；同时类别不均衡明显，正好支撑论文问题设定。")

    doc.add_heading("7.2 联邦数据划分", level=2)
    add_numbered(doc, [
        "IID：所有客户端随机均匀划分数据。",
        "Dirichlet Non-IID：使用 Dirichlet 分布控制客户端标签偏移，设置 α = 0.1, 0.3, 0.5。",
        "Label-shard Non-IID：按类别分片，使不同客户端主要拥有不同攻击类型。"
    ])
    add_why(doc, "IID 是理想情况，Dirichlet 是联邦学习论文常用设置，label-shard 是更极端的标签偏移压力测试。")

    doc.add_heading("7.3 对比方法", level=2)
    add_numbered(doc, [
        "Centralized CNN/MLP：集中式训练上限参考。",
        "Local-only：每个客户端只用本地数据训练，不联邦。",
        "FedAvg：基础联邦学习方法。",
        "FedAvg + class-weighted loss：验证类别加权的独立作用。",
        "FedProx：验证固定 proximal 约束的效果。",
        "FedDWC-style：验证动态加权聚类聚合的强基线效果。",
        "FedDWC-style + class-weighted loss：检验动态聚合与类别加权结合后的表现。",
        "FedProx + robust aggregation：验证鲁棒聚合效果。",
        "HDA-FedDWC-Prox：本文完整方法。"
    ])
    add_why(doc, "这些基线可以形成完整证据链，说明提升不是只来自模型调参，而是来自每个算法模块。")

    doc.add_heading("7.4 评价指标", level=2)
    add_bullets(doc, [
        "Accuracy：整体分类准确率。",
        "Macro-F1：平等对待每个类别，适合不均衡数据。",
        "Weighted-F1：反映总体加权性能。",
        "Balanced Accuracy：每类召回率平均值。",
        "Macro Recall：关注少数类召回。",
        "Per-class Recall：重点观察 flood 等少数攻击类别。",
        "Confusion Matrix：展示具体混淆关系。"
    ])
    add_why(doc, "入侵检测不能只看 accuracy，因为多数类会掩盖少数攻击类别的识别失败。")

    doc.add_heading("7.5 消融实验", level=2)
    add_numbered(doc, [
        "去掉类别加权：验证少数类性能是否下降。",
        "固定 μ 替代动态 μ_k：验证异质性感知 FedProx 是否有用。",
        "去掉更新幅度因子 r_k：验证异常更新抑制是否有用。",
        "去掉 exp(-γ h_k)：验证分布异质性权重是否有用。"
    ])
    add_why(doc, "消融实验用于证明每个模块都真的有效，否则审稿人会认为提升只是偶然调参。")

    doc.add_heading("7.6 鲁棒性实验", level=2)
    add_para(doc, "模拟异常客户端：malicious client ratio = 0%, 10%, 20%；attack type = sign-flip update。")
    add_para(doc, "对比方法：FedAvg mean、FedProx mean、FedDWC-style、FedProx median、FedProx trimmed mean、HDA-FedDWC-Prox。")
    add_why(doc, "鲁棒性必须通过异常客户端场景验证，不能只在正常训练条件下声称鲁棒。")

    doc.add_heading("八、预期结果写法", level=1)
    doc.add_heading("8.1 Non-IID 条件下的主结果", level=2)
    add_para(
        doc,
        "在 Dirichlet Non-IID 设置下，FedAvg 的性能随着 α 减小而下降，说明客户端标签分布偏移会导致全局模型收敛不稳定。"
        "与 FedAvg 相比，FedProx 在一定程度上缓解了客户端漂移，FedDWC-style 通过动态聚类加权进一步提高普通 Non-IID accuracy。"
        "本文方法的重点不是单纯超过 FedDWC 的 accuracy，而是在 [待填] 设置下取得更好的 macro-F1、balanced accuracy 或少数类 recall，表明动态异质性约束和类别不均衡处理对多分类 MQTT 入侵检测仍然必要。"
    )
    doc.add_heading("8.2 类别不均衡下的少数类识别", level=2)
    add_para(
        doc,
        "在少数类攻击识别方面，普通 FedAvg 更倾向于预测高频类别，导致 flood 等低频攻击的 recall 较低。加入类别加权损失后，少数类 recall 得到提升，"
        "说明类别权重能够提高低频攻击样本在本地训练中的贡献。完整 HDA-FedDWC-Prox 进一步提升 [待填：少数类 recall]，表明异质性感知训练和鲁棒聚合可以与类别加权形成互补。"
    )
    doc.add_heading("8.3 异常客户端下的鲁棒性", level=2)
    add_para(
        doc,
        "当引入 sign-flip 异常客户端时，mean 聚合方法性能明显下降，说明简单平均容易受到异常更新影响。Median 和 trimmed mean 聚合能够减弱部分异常更新，"
        "FedDWC-style 能够通过动态聚类降低一部分非典型更新的影响，但其权重仍主要依赖聚类和性能。HDA-FedDWC-Prox 通过同时考虑更新幅度和分布异质性，在 [待填] 恶意客户端比例下保持更稳定的 macro-F1。"
    )
    add_why(doc, "结果部分必须围绕实验观察写，不能提前过度解释；解释放到讨论部分。")

    doc.add_heading("九、讨论草稿", level=1)
    add_para(
        doc,
        "本文结果表明，在 IoT 入侵检测场景中，联邦学习性能不仅取决于模型结构，还受到客户端数据分布、类别不均衡和聚合鲁棒性的共同影响。"
        "单纯增加模型复杂度并不能解决 Non-IID 条件下的客户端漂移，也不能保证少数类攻击被充分识别。相比之下，将客户端分布异质性显式纳入本地优化和服务端聚合，"
        "可以使联邦训练过程更适合真实 IoT 环境。"
    )
    add_para(
        doc,
        "与 FedDWC 相比，本文方法不只关注动态聚合权重，还将类别不均衡和异常更新抑制显式纳入训练目标与聚合过程。本文方法利用类别计数估计客户端分布差异。与上传原始流量数据相比，类别计数的信息量更低，通信开销较小，并且可以直接服务于动态 FedProx 和聚合权重计算。"
        "然而，类别计数仍然属于客户端统计信息，可能在严格隐私场景下被认为具有泄露风险。因此，未来可以结合差分隐私或安全聚合机制，进一步降低统计信息暴露带来的风险。"
    )
    add_para(
        doc,
        "本文仍存在一定限制。首先，目前实验主要基于 MQTT-IoT-IDS2020 数据集，跨协议、跨设备和跨网络环境的泛化能力仍需在 CICIoT2023、Edge-IIoTset 或 ToN-IoT 等数据集上进一步验证。"
        "其次，本文主要模拟标签分布偏移，而真实 IoT 环境还可能存在特征分布偏移、概念漂移和时间漂移。最后，sign-flip 攻击是一种典型但简化的异常更新模式，未来还需要评估更复杂的数据投毒和后门攻击。"
    )
    add_why(doc, "讨论要解释结果意义，并主动说明边界和限制。这样比只写优点更可信。")

    doc.add_heading("十、结论草稿", level=1)
    add_para(
        doc,
        "本文提出 HDA-FedDWC-Prox，一种面向类别不均衡 IoT 入侵检测的异质性感知动态加权聚类联邦学习方法。与单纯 FedDWC 等动态聚合方法不同，该方法通过动态调整客户端 FedProx 约束、引入类别加权损失，"
        "并结合基于更新幅度和分布异质性的鲁棒聚合策略，缓解了 FedAvg 在 Non-IID、少数类攻击和异常客户端场景下的不稳定问题。"
        "在 MQTT-IoT-IDS2020 数据集上的实验表明，所提方法在 [待填：主要指标] 上优于多个联邦学习基线。"
        "该研究说明，在隐私受限的 IoT 入侵检测任务中，显式建模客户端异质性和类别不均衡是提升联邦学习可靠性的关键。"
    )

    doc.add_heading("十一、论文整体逻辑图", level=1)
    add_code(
        doc,
        "真实问题\n"
        "  ↓\n"
        "IoT 数据不能集中 + 客户端分布不同 + 攻击类别不均衡 + 可能有异常客户端\n"
        "  ↓\n"
        "FedAvg 在 Non-IID 下不足，FedDWC 是强动态聚合基线\n"
        "  ↓\n"
        "提出 HDA-FedDWC-Prox\n"
        "  ↓\n"
        "类别加权 loss：解决少数类攻击被忽略\n"
        "动态 μ_k FedProx：解决不同客户端 Non-IID 程度不同\n"
        "更新幅度鲁棒因子 r_k：解决异常客户端更新过大\n"
        "异质性感知聚合权重 a_k：解决简单样本数加权不合理\n"
        "  ↓\n"
        "实验验证：IID / Non-IID / 类别不均衡 / 异常客户端\n"
        "  ↓\n"
        "结论：在真实 IoT 联邦入侵检测场景下，不只比较 accuracy，还比较 macro-F1、少数类 recall 和异常客户端鲁棒性"
    )

    doc.add_heading("十二、正式实验前还缺的关键证据", level=1)
    add_numbered(doc, [
        "FedAvg、FedProx、FedDWC-style、HDA-FedDWC-Prox 在 IID 和 Non-IID 下的主结果表。",
        "不同 Dirichlet α 下的性能变化。",
        "类别加权前后每类 recall，尤其是 flood。",
        "去掉动态 μ_k、去掉 r_k、去掉类别加权的消融实验。",
        "异常客户端比例为 0%、10%、20% 时的鲁棒性实验。",
        "至少 3 个随机种子的均值和标准差。",
        "训练收敛曲线和混淆矩阵。"
    ])

    doc.add_heading("十三、最终方法运行命令", level=1)
    add_code(
        doc,
        "python advanced_federated_ids.py --preset hda_feddwc_prox ^\n"
        "  --rounds 30 --local-epochs 2 --num-clients 10 ^\n"
        "  --partition dirichlet --alpha 0.3 ^\n"
        "  --feddwc-clusters 2 ^\n"
        "  --results-dir results/final_hda_feddwc_prox"
    )
    add_why(
        doc,
        "`--preset hda_feddwc_prox` 会自动启用 FedProx、本地类别加权、动态 proximal 系数、FedDWC-style 聚合和异常更新抑制，代表本文最终方法。"
    )

    doc.save(OUTPUT)


if __name__ == "__main__":
    build_document()
    print(OUTPUT)
