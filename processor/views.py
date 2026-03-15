# processor/views.py

from django.shortcuts import render, redirect
from django.db.models import Sum, Count
from django.http import HttpResponse
from django.template.loader import get_template
from xhtml2pdf import pisa
import pandas as pd
import io

from .models import ReportSession, BillRecord
from .services import extract_bill_data, apply_custom_rounding

def upload_and_process_bills(request):
    session_id = request.session.get('report_session_id')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        # Determine the report session
        if action == 'new' or not session_id:
            report_session = ReportSession.objects.create()
            request.session['report_session_id'] = report_session.id
        else: # action == 'current'
            report_session = ReportSession.objects.get(id=session_id)
            
        # Process uploaded files
        bill_images = request.FILES.getlist('bill_images')
        for image in bill_images:
            record = BillRecord(report_session=report_session, image=image)
            record.save() # Save to get a file path
            
            # Extract data using OCR
            extracted_data = extract_bill_data(record.image.path)
            
            # Apply logic and update the record
            if extracted_data['total'] is not None:
                record.original_total = extracted_data['total']
                record.rounded_total = apply_custom_rounding(extracted_data['total'])
            if extracted_data['parcels'] is not None:
                record.parcel_count = extracted_data['parcels']
            
            record.save()
            
        return redirect('home')

    # GET request: Display current report data
    context = {
        'records': [],
        'summary': {},
        'session_id': session_id
    }

    if session_id:
        try:
            report_session = ReportSession.objects.get(id=session_id)
            records = report_session.bills.all().order_by('-created_at')
            summary = records.aggregate(
                total_rounded_sum=Sum('rounded_total'),
                total_parcels=Sum('parcel_count'),
                bill_count=Count('id')
            )
            context['records'] = records
            context['summary'] = summary
        except ReportSession.DoesNotExist:
            # Handle case where session ID is invalid
            del request.session['report_session_id']
            context['session_id'] = None
    
    return render(request, 'processor/upload.html', context)

def download_csv(request, session_id):
    records = BillRecord.objects.filter(report_session_id=session_id).values(
        'original_total', 'rounded_total', 'parcel_count', 'created_at'
    )
    df = pd.DataFrame(list(records))
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="report_{session_id}.csv"'
    df.to_csv(path_or_buf=response, index=False)
    return response

def download_pdf(request, session_id):
    report_session = ReportSession.objects.get(id=session_id)
    records = report_session.bills.all()
    summary = records.aggregate(
        total_rounded_sum=Sum('rounded_total'),
        total_parcels=Sum('parcel_count')
    )
    
    template_path = 'processor/report_pdf.html'
    context = {'records': records, 'summary': summary, 'session': report_session}
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="report_{session_id}.pdf"'
    
    template = get_template(template_path)
    html = template.render(context)
    
    # Create a PDF
    pisa_status = pisa.CreatePDF(html, dest=response)
    if pisa_status.err:
       return HttpResponse('We had some errors <pre>' + html + '</pre>')
    return response