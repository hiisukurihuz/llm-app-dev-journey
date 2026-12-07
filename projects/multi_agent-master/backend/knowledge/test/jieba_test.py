import jieba

#词语级分词
query="电脑开机没有反应了"

print(jieba.lcut(query))