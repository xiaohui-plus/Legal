import chromadb

# 连接向量数据库
client = chromadb.PersistentClient(path=r'F:\Project\Legal\back\PythonProject2\legal_vector_db\legal_vector_db')

# 获取法律知识集合
try:
    collection = client.get_collection('legal_knowledge')
    print('集合连接成功')
    print(f'集合中记录数量: {collection.count()}')
    
    # 测试检索
    results = collection.query(
        query_texts=['劳动合同试用期'],
        n_results=10
    )
    
    print('\n检索结果数量:', len(results['documents'][0]) if results['documents'] else 0)
    print('\n前5个结果:')
    for i, doc in enumerate(results['documents'][0][:5]):
        print(f'\n{i+1}. {doc[:300]}...')
    
    print('\n前5个结果的元数据:')
    for i, meta in enumerate(results['metadatas'][0][:5]):
        print(f'\n{i+1}. {meta}')
        
except Exception as e:
    print(f'错误: {e}')
