from flask import Blueprint, render_template, request, make_response, flash
from flask_login import login_required, current_user
from backend.extensions import db
from backend.models import Income, Expense, Category
from backend.utils.helpers import get_unread_notifications
from datetime import datetime, date
import json
import io

reports_bp = Blueprint('reports', __name__)


def _get_report_data(uid, start_date, end_date):
    incomes = Income.query.filter(
        Income.user_id == uid,
        Income.date >= start_date,
        Income.date <= end_date
    ).order_by(Income.date.desc()).all()

    expenses = Expense.query.filter(
        Expense.user_id == uid,
        Expense.date >= start_date,
        Expense.date <= end_date
    ).order_by(Expense.date.desc()).all()

    total_income = sum(i.amount for i in incomes)
    total_expense = sum(e.amount for e in expenses)
    net_savings = total_income - total_expense

    # Category breakdown
    cat_breakdown = {}
    for e in expenses:
        cat = Category.query.get(e.category_id) if e.category_id else None
        cat_name = cat.name if cat else 'Uncategorized'
        cat_icon = cat.icon if cat else '💸'
        cat_color = cat.color if cat else '#999'
        if cat_name not in cat_breakdown:
            cat_breakdown[cat_name] = {'amount': 0, 'count': 0, 'icon': cat_icon, 'color': cat_color}
        cat_breakdown[cat_name]['amount'] += e.amount
        cat_breakdown[cat_name]['count'] += 1

    cat_list = sorted(cat_breakdown.items(), key=lambda x: x[1]['amount'], reverse=True)
    # Build combined sorted transaction list
    all_transactions = []
    for i in incomes:
        all_transactions.append({
            'type': 'income', 'date': i.date,
            'description': i.source, 'type_label': 'Income',
            'amount': i.amount, 'category': '—'
        })
    for e in expenses:
        cat_name = e.category.name if e.category else 'Uncategorized'
        all_transactions.append({
            'type': 'expense', 'date': e.date,
            'description': e.description, 'type_label': 'Expense',
            'amount': e.amount, 'category': cat_name
        })
    all_transactions.sort(key=lambda x: x['date'], reverse=True)

    return {
        'incomes': incomes,
        'expenses': expenses,
        'all_transactions': all_transactions,
        'total_income': total_income,
        'total_expense': total_expense,
        'net_savings': net_savings,
        'cat_breakdown': cat_list,
        'savings_rate': (net_savings / total_income * 100) if total_income > 0 else 0
    }


@reports_bp.route('/')
@login_required
def index():
    uid = current_user.id
    now = datetime.utcnow()
    report_type = request.args.get('type', 'monthly')
    month = request.args.get('month', now.month, type=int)
    year = request.args.get('year', now.year, type=int)
    start_str = request.args.get('start_date')
    end_str = request.args.get('end_date')

    if report_type == 'monthly':
        start_date = date(year, month, 1)
        import calendar
        last_day = calendar.monthrange(year, month)[1]
        end_date = date(year, month, last_day)
        period = datetime(year, month, 1).strftime('%B %Y')
    elif report_type == 'yearly':
        start_date = date(year, 1, 1)
        end_date = date(year, 12, 31)
        period = str(year)
    else:
        start_date = datetime.strptime(start_str, '%Y-%m-%d').date() if start_str else date(now.year, 1, 1)
        end_date = datetime.strptime(end_str, '%Y-%m-%d').date() if end_str else date(now.year, now.month, now.day)
        period = f"{start_date} to {end_date}"

    data = _get_report_data(uid, start_date, end_date)
    notifications = get_unread_notifications(uid)

    # Chart data
    cat_labels = json.dumps([r[0] for r in data['cat_breakdown']])
    cat_values = json.dumps([r[1]['amount'] for r in data['cat_breakdown']])
    cat_colors = json.dumps([r[1]['color'] for r in data['cat_breakdown']])

    return render_template('reports/index.html',
        data=data, period=period,
        report_type=report_type, month=month, year=year,
        start_date=start_date, end_date=end_date,
        notifications=notifications,
        cat_labels=cat_labels, cat_values=cat_values, cat_colors=cat_colors
    )


@reports_bp.route('/download-pdf')
@login_required
def download_pdf():
    uid = current_user.id
    now = datetime.utcnow()
    report_type = request.args.get('type', 'monthly')
    month = request.args.get('month', now.month, type=int)
    year = request.args.get('year', now.year, type=int)
    start_str = request.args.get('start_date')
    end_str = request.args.get('end_date')

    if report_type == 'monthly':
        start_date = date(year, month, 1)
        import calendar
        last_day = calendar.monthrange(year, month)[1]
        end_date = date(year, month, last_day)
        period = datetime(year, month, 1).strftime('%B %Y')
    elif report_type == 'yearly':
        start_date = date(year, 1, 1)
        end_date = date(year, 12, 31)
        period = str(year)
    else:
        start_date = datetime.strptime(start_str, '%Y-%m-%d').date() if start_str else date(now.year, 1, 1)
        end_date = datetime.strptime(end_str, '%Y-%m-%d').date() if end_str else date(now.year, now.month, now.day)
        period = f"{start_date} to {end_date}"

    data = _get_report_data(uid, start_date, end_date)

    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.lib import colors
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4,
                                rightMargin=0.75*inch, leftMargin=0.75*inch,
                                topMargin=0.75*inch, bottomMargin=0.75*inch)
        styles = getSampleStyleSheet()
        story = []

        # Header
        title_style = ParagraphStyle('Title', parent=styles['Title'],
                                     fontSize=22, textColor=colors.HexColor('#4f46e5'),
                                     spaceAfter=6, alignment=TA_CENTER)
        sub_style = ParagraphStyle('Sub', parent=styles['Normal'],
                                   fontSize=12, textColor=colors.HexColor('#6b7280'),
                                   spaceAfter=4, alignment=TA_CENTER)

        story.append(Paragraph("Virtual Smart Wallet", title_style))
        story.append(Paragraph(f"Financial Report — {period}", sub_style))
        story.append(Paragraph(f"Generated: {now.strftime('%d %B %Y, %H:%M')}", sub_style))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#4f46e5')))
        story.append(Spacer(1, 0.2*inch))

        # Summary
        summary_style = ParagraphStyle('SH', parent=styles['Heading2'],
                                       textColor=colors.HexColor('#1f2937'), fontSize=14)
        story.append(Paragraph("Financial Summary", summary_style))
        summary_data = [
            ['Metric', 'Amount'],
            ['Total Income', f'Rs. {data["total_income"]:,.2f}'],
            ['Total Expenses', f'Rs. {data["total_expense"]:,.2f}'],
            ['Net Savings', f'Rs. {data["net_savings"]:,.2f}'],
            ['Savings Rate', f'{data["savings_rate"]:.1f}%'],
        ]
        t = Table(summary_data, colWidths=[3*inch, 3*inch])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#4f46e5')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,0), 11),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#f9fafb'), colors.white]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e5e7eb')),
            ('FONTSIZE', (0,1), (-1,-1), 10),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('TEXTCOLOR', (1,3), (1,3),
             colors.HexColor('#16a34a') if data['net_savings'] >= 0 else colors.HexColor('#dc2626')),
        ]))
        story.append(t)
        story.append(Spacer(1, 0.3*inch))

        # Category Breakdown
        if data['cat_breakdown']:
            story.append(Paragraph("Category-wise Expenses", summary_style))
            cat_table_data = [['Category', 'Amount', 'Transactions', '% of Total']]
            for cat_name, cat_info in data['cat_breakdown']:
                pct = (cat_info['amount'] / data['total_expense'] * 100) if data['total_expense'] > 0 else 0
                cat_table_data.append([
                    cat_name,
                    f'Rs. {cat_info["amount"]:,.2f}',
                    str(cat_info['count']),
                    f'{pct:.1f}%'
                ])
            ct = Table(cat_table_data, colWidths=[2.5*inch, 1.8*inch, 1.2*inch, 1*inch])
            ct.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#6366f1')),
                ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('ALIGN', (1,0), (-1,-1), 'CENTER'),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#f0f9ff'), colors.white]),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e5e7eb')),
                ('FONTSIZE', (0,0), (-1,-1), 10),
                ('TOPPADDING', (0,0), (-1,-1), 7),
                ('BOTTOMPADDING', (0,0), (-1,-1), 7),
            ]))
            story.append(ct)
            story.append(Spacer(1, 0.3*inch))

        # Recent Transactions
        story.append(Paragraph("Transactions", summary_style))
        tx_data = [['Date', 'Description', 'Type', 'Amount']]
        all_tx = []
        for i in data['incomes'][:20]:
            all_tx.append((i.date, i.source, 'Income', i.amount))
        for e in data['expenses'][:20]:
            all_tx.append((e.date, e.description, 'Expense', e.amount))
        all_tx.sort(key=lambda x: x[0], reverse=True)
        for tx in all_tx[:25]:
            tx_data.append([
                tx[0].strftime('%d/%m/%Y'), tx[1][:30], tx[2],
                f'Rs. {tx[3]:,.2f}'
            ])
        tt = Table(tx_data, colWidths=[1.2*inch, 3*inch, 1*inch, 1.3*inch])
        tt.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#f8fafc'), colors.white]),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e5e7eb')),
            ('FONTSIZE', (0,0), (-1,-1), 9),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ]))
        # Color income/expense rows
        for i, row in enumerate(tx_data[1:], 1):
            if row[2] == 'Income':
                tt.setStyle(TableStyle([('TEXTCOLOR', (3,i), (3,i), colors.HexColor('#16a34a'))]))
            else:
                tt.setStyle(TableStyle([('TEXTCOLOR', (3,i), (3,i), colors.HexColor('#dc2626'))]))
        story.append(tt)

        # Footer
        story.append(Spacer(1, 0.3*inch))
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#e5e7eb')))
        footer_style = ParagraphStyle('Footer', parent=styles['Normal'],
                                      fontSize=8, textColor=colors.gray, alignment=TA_CENTER)
        story.append(Paragraph("Generated by Virtual Smart Wallet — Your Financial Companion", footer_style))

        doc.build(story)
        buffer.seek(0)
        response = make_response(buffer.read())
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename=report_{period.replace(" ", "_")}.pdf'
        return response

    except Exception as e:
        flash(f'PDF generation error: {str(e)}', 'danger')
        from flask import redirect, url_for
        return redirect(url_for('reports.index'))
