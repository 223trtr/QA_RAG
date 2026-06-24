# -*- coding:utf-8 -*-
import pymysql
# 导入pandas
import pandas as pd
# 导入配置和日志
import sys, os
# 获取当前文件所在目录的绝对路径
current_dir = os.path.dirname(os.path.abspath(__file__))
# print(f'current_dir--》{current_dir}')
module_dir = os.path.dirname(current_dir)
# print(f'module_dir--》{module_dir}')
project_root = os.path.dirname(module_dir)
sys.path.insert(0, project_root)
from base import Config, logger

class MySQLClient:
    def __init__(self):
        # 初始化日志
        self.logger = logger
        try:
            # 连接 MySQL 数据库
            self.connection = pymysql.connect(
                host=Config().MYSQL_HOST,
                user=Config().MYSQL_USER,
                port=Config().MYSQL_PORT,
                password=Config().MYSQL_PASSWORD,
                database=Config().MYSQL_DATABASE,
                charset='utf8mb4',
            )
            # 创建游标
            self.cursor = self.connection.cursor()
            # 记录连接成功
            self.logger.info("MySQL 连接成功")
        except pymysql.MySQLError as e:
            # 记录连接失败
            self.logger.error(f"MySQL 连接失败: {e}")
            raise


    def create_table(self):
        create_table_query = '''
        CREATE TABLE IF NOT EXISTS jpkb (
            id INT AUTO_INCREMENT PRIMARY KEY,
            subject_name VARCHAR(50),
            question TEXT,
            answer TEXT,
            INDEX idx_subject (subject_name),
            INDEX idx_question (question(255))
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        '''
        try:
            self.cursor.execute(create_table_query)
            self.connection.commit()
            self.logger.info("表创建成功")
        except pymysql.MySQLError as e:
            self.logger.error(f"表创建失败: {e}")
            raise

    def count_jpkb(self) -> int:
        try:
            self.cursor.execute("SELECT COUNT(*) FROM jpkb")
            return self.cursor.fetchone()[0]
        except pymysql.MySQLError:
            return 0

    def insert_data(self, csv_path, skip_if_exists=True):
        try:
            self.create_table()
            if skip_if_exists and self.count_jpkb() > 0:
                self.logger.info(f"jpkb 已有 {self.count_jpkb()} 条数据，跳过导入")
                return 0
            data = pd.read_csv(csv_path)
            inserted = 0
            for _, row in data.iterrows():
                insert_query = "INSERT INTO jpkb (subject_name, question, answer) VALUES (%s, %s, %s)"
                self.cursor.execute(insert_query, (row["学科名称"], row["问题"], row["答案"]))
                inserted += 1
            self.connection.commit()
            self.logger.info(f"MySQL 数据插入成功，共 {inserted} 条")
            return inserted
        except Exception as e:
            self.logger.error(f'Mysql数据插入失败:{e}')
            self.connection.rollback()
            raise

    def fetch_questions(self):
        # 获取所有问题
        try:
            # 执行查询
            self.cursor.execute("SELECT question FROM jpkb")
            # 获取结果
            #   # results:(('static静态方法使用非静态变量',), ...)
            results = self.cursor.fetchall()
            # 记录获取成功
            self.logger.info("成功获取问题")
            # 返回结果
            return results
        except pymysql.MySQLError as e:
            # 记录查询失败
            self.logger.error(f"查询失败: {e}")
            # 返回空列表
            return []

    def fetch_answer(self, question):
        # 获取指定问题的答案
        try:
            # 执行查询
            self.cursor.execute("SELECT answer FROM jpkb WHERE question=%s", (question,))
            # 获取结果
            result = self.cursor.fetchone()
            # print(f'result--》{result}')
            # 返回答案或 None
            return result[0] if result else None
        except pymysql.MySQLError as e:
            # 记录答案获取失败
            self.logger.error(f"答案获取失败: {e}")
            # 返回 None
            return None

    def close(self):
        # 关闭数据库连接
        try:
            # 关闭连接
            self.connection.close()
            # 记录关闭成功
            self.logger.info("MySQL 连接已关闭")
        except pymysql.MySQLError as e:
            # 记录关闭失败
            self.logger.error(f"关闭连接失败: {e}")
if __name__ == '__main__':
    mysql_client = MySQLClient()
    # mysql_client.create_table()
    # mysql_client.insert_data(csv_path='../data/JP学科知识问答.csv')
    # results = mysql_client.fetch_questions()
    # print(f'results--》{results}')
    a = mysql_client.fetch_answer(question="在磁盘中无法新建文本文档")
    print(f'a--》{a}')
    mysql_client.close()














