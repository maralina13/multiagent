from app.web import render_form, render_result


def test_render_form_contains_project_textarea():
    html = render_form("Тестовый проект")

    assert "<form" in html
    assert "Тестовый проект" in html
    assert "Запустить workflow" in html


def test_render_result_contains_validation_status():
    html = render_result("Команда делает учебный IT-проект за 2 недели.", max_revisions=1)

    assert "Workflow завершён" in html
    assert "Validation status" in html
    assert "approved" in html

