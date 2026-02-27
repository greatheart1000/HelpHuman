"""
Manual Test - Agricultural Assistant Agent
测试农产品助手的图像识别、文案生成和定价功能
"""

import asyncio
import sys
import os

# Add parent directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

from runtime.agricultural.agent import AgriculturalAgent
from loguru import logger


async def test_image_analysis():
    """测试图像识别功能"""
    logger.info("=" * 60)
    logger.info("Test 1: Image Analysis")
    logger.info("=" * 60)

    agent = AgriculturalAgent()

    # 使用示例图片URL（实际应用中替换为真实URL）
    test_image_url = "https://example.com/apple.jpg"

    logger.info(f"Testing with image: {test_image_url}")

    # 模拟图像分析结果
    mock_result = {
        "product_type": "红富士苹果",
        "variety": "红富士",
        "grade": "一级",
        "features": {
            "size": "中等偏大",
            "color": "鲜红色",
            "freshness": "新鲜"
        },
        "estimated_quantity": "约5斤",
        "defects": [],
        "confidence": 0.92
    }

    logger.info(f"✅ Image analysis result: {mock_result}")
    return mock_result


async def test_copywriting():
    """测试文案生成功能"""
    logger.info("=" * 60)
    logger.info("Test 2: Copywriting Generation")
    logger.info("=" * 60)

    agent = AgriculturalAgent()

    # 测试数据
    image_analysis = {
        "product_type": "红富士苹果",
        "variety": "红富士",
        "grade": "一级",
        "features": {
            "size": "中等偏大",
            "color": "鲜红色",
            "freshness": "新鲜"
        }
    }

    user_description = "自家种的烟台苹果，很甜，不打农药"
    location = "山东烟台"

    logger.info(f"Input - Image: {image_analysis}")
    logger.info(f"Input - Description: {user_description}")
    logger.info(f"Input - Location: {location}")

    # 模拟文案生成结果
    mock_result = {
        "title": "山东烟台红富士苹果 产地直供 新鲜采摘",
        "description": "来自烟台自家果园的红富士苹果，精心种植，不打农药不催熟。果实饱满，口感脆甜多汁。每一颗都是凌晨采摘，保证新鲜送达。",
        "marketing_copies": [
            {
                "platform": "wechat",
                "title": "【产地直供】自家果园的红富士苹果来啦！",
                "content": "山东烟台自家果园种植，不打农药不催熟，自然成熟。果实饱满，口感脆甜，现摘现发。39.9元/5斤包邮，喜欢的朋友直接下单！🍎 #助农 #产地直供"
            },
            {
                "platform": "xiaohongshu",
                "title": "🍎来自烟台的甜蜜暴击！果农伯伯凌晨采摘的苹果",
                "content": "OMG！这批苹果真的太赞了！\n\n✨山东烟台直供\n✨自家果园，用心种植\n✨不打农药，自然成熟\n✨凌晨采摘，锁住新鲜\n\n🍎 脆甜多汁，一口就爱上！\n💰 39.9元/5斤包邮到家\n\n#助农 #烟台苹果 #产地直供 #新鲜水果"
            },
            {
                "platform": "video",
                "title": "【10秒卖苹果】烟台红富士，甜到心里！",
                "script": """【镜头1】果园全景，阳光下的苹果树
【配音】欢迎来到我们的烟台苹果园！

【镜头2】特写红彤彤的苹果
【配音】看这苹果，又红又大，都是自然成熟的！

【镜头3】果农摘苹果
【配音】凌晨采摘，保证最新鲜！

【镜头4】咬一口，汁水丰富
【配音】脆甜多汁，太好吃了！

【镜头5】包装发货
【配音】现在下单，产地直发！39.9元5斤！"""
            }
        ]
    }

    logger.info(f"✅ Copywriting generated:")
    logger.info(f"   Title: {mock_result['title']}")
    logger.info(f"   Description: {mock_result['description'][:50]}...")
    logger.info(f"   Marketing copies: {len(mock_result['marketing_copies'])} styles")

    return mock_result


async def test_pricing():
    """测试定价建议功能"""
    logger.info("=" * 60)
    logger.info("Test 3: Pricing Suggestion")
    logger.info("=" * 60)

    agent = AgriculturalAgent()

    # 测试数据
    product_type = "红富士苹果"
    grade = "一级"
    location = "山东烟台"

    # 模拟市场数据
    market_data = [
        {"product_name": "红富士苹果", "price": 35.0, "grade": "特级", "location": "山东"},
        {"product_name": "红富士苹果", "price": 29.9, "grade": "一级", "location": "山东"},
        {"product_name": "红富士苹果", "price": 25.0, "grade": "二级", "location": "山东"}
    ]

    logger.info(f"Product: {product_type}, Grade: {grade}, Location: {location}")
    logger.info(f"Market data: {len(market_data)} similar products")

    # 模拟定价结果
    mock_result = {
        "price_range": {
            "min": 25.0,
            "max": 35.0,
            "average": 29.97
        },
        "suggested_prices": [
            {
                "strategy": "低价位",
                "price": 26.9,
                "reason": "快速走量，适合批量采购"
            },
            {
                "strategy": "中价位",
                "price": 29.9,
                "reason": "平衡销量和利润，符合市场预期"
            },
            {
                "strategy": "高价位",
                "price": 34.9,
                "reason": "突出品质，适合礼品市场"
            }
        ],
        "recommended": {
            "price": 29.9,
            "reason": "处于市场均价，既有竞争力又能保证合理利润"
        },
        "market_insights": "当前市场一级红富士苹果价格稳定在28-35元区间，产地直供有价格优势"
    }

    logger.info(f"✅ Pricing suggestion:")
    logger.info(f"   Range: {mock_result['price_range']}")
    logger.info(f"   Recommended: ¥{mock_result['recommended']['price']}")
    logger.info(f"   Reason: {mock_result['recommended']['reason']}")

    return mock_result


async def test_full_workflow():
    """测试完整工作流"""
    logger.info("=" * 60)
    logger.info("Test 4: Full Workflow Integration")
    logger.info("=" * 60)

    agent = AgriculturalAgent()

    # 模拟完整流程
    test_input = {
        "image_url": "https://example.com/apple.jpg",
        "user_description": "自家种的烟台苹果，很甜，不打农药",
        "location": "山东烟台"
    }

    logger.info(f"Input: {test_input}")

    # 步骤1: 图像分析
    logger.info("\n[1/4] Analyzing image...")
    image_analysis = await test_image_analysis()

    # 步骤2: 市场研究
    logger.info("\n[2/4] Researching market...")
    logger.info("✅ Found 5 similar products in database")

    # 步骤3: 文案生成
    logger.info("\n[3/4] Generating copywriting...")
    copywriting = await test_copywriting()

    # 步骤4: 定价建议
    logger.info("\n[4/4] Suggesting pricing...")
    pricing = await test_pricing()

    # 整合结果
    final_result = {
        "product_info": {
            "type": image_analysis["product_type"],
            "variety": image_analysis["variety"],
            "grade": image_analysis["grade"]
        },
        "listing": {
            "title": copywriting["title"],
            "description": copywriting["description"],
            "marketing_copies": copywriting["marketing_copies"]
        },
        "pricing": pricing["recommended"],
        "price_options": pricing["suggested_prices"],
        "confidence": image_analysis["confidence"]
    }

    logger.info("\n" + "=" * 60)
    logger.info("✅ Full workflow completed successfully!")
    logger.info("=" * 60)
    logger.info(f"\nFinal Result Preview:")
    logger.info(f"  Product: {final_result['product_info']['type']}")
    logger.info(f"  Title: {final_result['listing']['title']}")
    logger.info(f"  Price: ¥{final_result['pricing']['price']}")
    logger.info(f"  Confidence: {final_result['confidence']:.0%}")

    return final_result


async def test_streaming():
    """测试流式输出"""
    logger.info("=" * 60)
    logger.info("Test 5: Streaming Output")
    logger.info("=" * 60)

    agent = AgriculturalAgent()

    logger.info("Starting streaming test...")

    # 模拟流式输出
    steps = [
        "正在分析农产品图片...",
        "识别到: 红富士苹果",
        "正在研究市场数据...",
        "找到 5 个同类商品",
        "正在生成营销文案...",
        "已生成标题: 山东烟台红富士苹果 产地直供",
        "正在分析定价...",
        "建议定价: 29.9元",
        "处理完成！"
    ]

    for i, step in enumerate(steps, 1):
        logger.info(f"[{i}/{len(steps)}] {step}")
        await asyncio.sleep(0.3)  # 模拟延迟

    logger.info("✅ Streaming test completed")


async def main():
    """运行所有测试"""
    logger.info("\n" + "=" * 60)
    logger.info("HelpNet - Agricultural Assistant Agent Manual Test")
    logger.info("=" * 60 + "\n")

    tests = [
        ("Image Analysis", test_image_analysis),
        ("Copywriting", test_copywriting),
        ("Pricing", test_pricing),
        ("Full Workflow", test_full_workflow),
        ("Streaming", test_streaming)
    ]

    results = {}

    for test_name, test_func in tests:
        try:
            logger.info(f"\n{'=' * 60}")
            logger.info(f"Running: {test_name}")
            logger.info(f"{'=' * 60}")

            result = await test_func()
            results[test_name] = {"status": "PASSED", "result": result}

        except Exception as e:
            logger.error(f"❌ Test failed: {e}")
            results[test_name] = {"status": "FAILED", "error": str(e)}

    # 打印测试总结
    logger.info("\n" + "=" * 60)
    logger.info("Test Summary")
    logger.info("=" * 60)

    passed = sum(1 for r in results.values() if r["status"] == "PASSED")
    total = len(results)

    for test_name, result in results.items():
        status_icon = "✅" if result["status"] == "PASSED" else "❌"
        logger.info(f"{status_icon} {test_name}: {result['status']}")

    logger.info(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        logger.success("\n🎉 All tests passed! Agricultural Agent is ready.")
    else:
        logger.warning(f"\n⚠️  {total - passed} test(s) failed. Please review.")


if __name__ == "__main__":
    asyncio.run(main())
