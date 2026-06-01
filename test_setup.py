"""
快速测试脚本 - 验证数据加载和环境
"""

import torch
import sys
import os

# 设置UTF-8编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def test_environment():
    """测试环境配置"""
    print("="*70)
    print("环境检查")
    print("="*70)

    print(f"Python版本: {sys.version}")
    print(f"PyTorch版本: {torch.__version__}")
    print(f"CUDA可用: {torch.cuda.is_available()}")

    if torch.cuda.is_available():
        print(f"CUDA版本: {torch.version.cuda}")
        print(f"GPU设备: {torch.cuda.get_device_name(0)}")
        print(f"GPU内存: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
    else:
        print("将使用CPU训练（建议使用GPU加速）")

    print("\n✓ 环境检查完成")


def test_data_loading():
    """测试数据加载"""
    print("\n" + "="*70)
    print("测试数据加载")
    print("="*70)

    try:
        from data_loader import load_mqtt_data

        print("\n正在加载MQTT数据集...")
        train_dataset, test_dataset, feature_names, label_encoder, scaler = load_mqtt_data(
            data_path='archive/Data/FINAL_CSV',
            use_reduced=True,
            verbose=True
        )

        print("\n✓ 数据加载成功！")

        # 显示数据信息
        print("\n数据集信息:")
        print(f"  训练集大小: {len(train_dataset)}")
        print(f"  测试集大小: {len(test_dataset)}")
        print(f"  特征数量: {train_dataset.features.shape[1]}")
        print(f"  类别数量: {len(label_encoder.classes_)}")
        print(f"  类别名称: {list(label_encoder.classes_)}")

        # 测试数据访问
        sample_x, sample_y = train_dataset[0]
        print(f"\n第一个样本:")
        print(f"  特征形状: {sample_x.shape}")
        print(f"  标签: {sample_y.item()} ({label_encoder.classes_[sample_y]})")

        return True

    except Exception as e:
        print(f"\n✗ 数据加载失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_model():
    """测试模型创建"""
    print("\n" + "="*70)
    print("测试模型创建")
    print("="*70)

    try:
        from advanced_federated_ids import ResidualTabularIDS

        # 创建模型
        model = ResidualTabularIDS(input_features=34, num_classes=6)
        print(f"\n✓ 模型创建成功")
        print(f"  模型参数数量: {sum(p.numel() for p in model.parameters()):,}")

        # 测试前向传播
        import torch
        dummy_input = torch.randn(10, 34)
        output = model(dummy_input)
        print(f"  输入形状: {dummy_input.shape}")
        print(f"  输出形状: {output.shape}")

        return True

    except Exception as e:
        print(f"\n✗ 模型测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("\n" + "="*70)
    print("联邦学习系统 - 快速测试")
    print("="*70)

    # 测试环境
    test_environment()

    # 测试数据加载
    data_ok = test_data_loading()

    # 测试模型
    model_ok = test_model()

    # 总结
    print("\n" + "="*70)
    print("测试总结")
    print("="*70)

    if data_ok and model_ok:
        print("✓ 所有测试通过！")
        print("\n下一步:")
        print("  运行正式实验: python advanced_federated_ids.py --preset hda_feddwc_prox")
    else:
        print("✗ 部分测试失败，请检查错误信息")

    print("="*70)


if __name__ == "__main__":
    main()
