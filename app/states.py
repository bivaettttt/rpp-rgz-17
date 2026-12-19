from fastapi import HTTPException


class State:
    actions = {}

    def check_action(self, action, role):
        if action not in self.actions:
            raise HTTPException(409, 'Действие недопустимо в текущем состоянии')
        if role != self.actions[action]:
            raise HTTPException(403, 'Роль не имеет права выполнить действие')

    def execute(self, article, action, data):
        getattr(self, action)(article, data)

    def submit(self, article, data):
        if data.title is not None:
            article.title = data.title
        if data.text is not None:
            article.text = data.text
        article.status = 'on_review'


class Draft(State):
    actions = {'submit': 'author'}


class OnReview(State):
    actions = {'request_revision': 'editor', 'reject': 'editor', 'send_check': 'editor'}

    def request_revision(self, article, data):
        article.status = 'revision'

    def reject(self, article, data):
        article.status = 'rejected'

    def send_check(self, article, data):
        article.status = 'checking'


class Revision(State):
    actions = {'submit': 'author', 'expire': 'system'}

    def expire(self, article, data):
        article.status = 'expired'


class Checking(State):
    actions = {'proofread': 'proofreader', 'legal_check': 'lawyer'}

    def proofread(self, article, data):
        if article.proofreading_result is not None or data.proofreading_result is None:
            raise HTTPException(422, 'Нужен результат незавершённой корректуры')
        article.proofreading_result = data.proofreading_result
        self.finish(article)

    def legal_check(self, article, data):
        if article.legal_result is not None or data.legal_result is None:
            raise HTTPException(422, 'Нужен результат незавершённой юридической проверки')
        article.legal_result = data.legal_result
        self.finish(article)

    def finish(self, article):
        if article.proofreading_result is None or article.legal_result is None:
            return
        if article.proofreading_result == article.legal_result == 'approved':
            article.status = 'ready'
        else:
            article.status = 'rejected'


class Ready(State):
    actions = {'publish': 'editor'}

    def publish(self, article, data):
        article.status = 'published'


class Published(State):
    pass


class Rejected(State):
    pass


class Expired(State):
    pass


STATES = {
    'draft': Draft, 'on_review': OnReview, 'revision': Revision,
    'checking': Checking, 'ready': Ready, 'published': Published,
    'rejected': Rejected, 'expired': Expired,
}
