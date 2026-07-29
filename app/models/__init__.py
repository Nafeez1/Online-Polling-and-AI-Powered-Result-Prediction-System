# Import all models here so Flask-Migrate can detect them
from app.models.user import User
from app.models.poll import Poll, PollOption
from app.models.vote import Vote
from app.models.prediction import Prediction, ModelEvaluation, AIInsight
from app.models.audit_log import AuditLog
