from sqlalchemy import Column, Integer, String, Float, ForeignKey, Table, Boolean
from sqlalchemy.orm import relationship
from ..database import Base

# 多对多关联表
question_tags = Table(
    "question_tags",
    Base.metadata,
    Column("question_id", Integer, ForeignKey("questions.id"), primary_key=True),
    Column("tag_id", Integer, ForeignKey("tags.id"), primary_key=True)
)

class Tag(Base):
    """知识点标签表"""
    __tablename__ = "tags"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True, nullable=False, comment="知识点名称")
    
    # 关系
    questions = relationship("Question", secondary=question_tags, back_populates="tags")
    stats = relationship("TagStats", back_populates="tag", uselist=False)

class TagStats(Base):
    """知识点统计与自适应状态表"""
    __tablename__ = "tag_stats"

    id = Column(Integer, primary_key=True, index=True)
    tag_id = Column(Integer, ForeignKey("tags.id"), unique=True, nullable=False)
    
    correct_count = Column(Integer, default=0, comment="正确总数")
    total_count = Column(Integer, default=0, comment="练习总数")
    accuracy_rate = Column(Float, default=0.0, comment="正确率")
    
    is_weak = Column(Boolean, default=False, comment="是否为薄弱点")
    is_locked = Column(Boolean, default=False, comment="是否进入专题锁定突破状态")
    
    # 关系
    tag = relationship("Tag", back_populates="stats")
