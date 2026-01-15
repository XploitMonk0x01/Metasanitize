"""
Main CLI interface for MetaSanitize.
Simplified to: scan, clean, inject, diff
"""

import click
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
import json

from ..core.engine import MetadataEngine
from ..privacy.analyzer import PrivacyAnalyzer
from ..profiles.generator import DummyMetadataGenerator
from ..utils.batch import BatchProcessor

console = Console()


@click.group()
@click.version_option(version='0.1.0')
def cli():
    """MetaSanitize - Privacy-Focused Metadata Tool"""
    pass


@cli.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--json', 'as_json', is_flag=True, help='Output as JSON')
@click.option('--output', '-o', type=click.Path(), help='Save report to file')
def scan(file_path, as_json, output):
    """Scan file and display metadata with privacy analysis."""
    file_path = Path(file_path)
    
    try:
        console.print(f'[cyan]Scanning:[/cyan] {file_path.name}')
        
        engine = MetadataEngine()
        record = engine.extract(file_path)
        
        analyzer = PrivacyAnalyzer()
        risk = analyzer.analyze(record)
        
        if as_json:
            output_data = {
                'file': str(file_path),
                'file_type': record.file_type,
                'file_size': record.file_size,
                'risk_score': risk.score,
                'risk_level': risk.level,
                'fields': [
                    {
                        'key': f.key,
                        'value': f.value,
                        'category': f.category,
                        'risk_score': f.risk_score,
                        'sensitive': f.sensitive,
                    }
                    for f in record.fields
                ],
                'recommendations': risk.recommendations,
            }
            output_str = json.dumps(output_data, indent=2, default=str)
            
            if output:
                Path(output).write_text(output_str)
                console.print(f'[green]OK[/green] Report saved to {output}')
            else:
                console.print(output_str)
        else:
            _display_scan_results(record, risk)
            
            if output:
                report = analyzer.generate_report(record, risk)
                Path(output).write_text(report)
                console.print(f'[green]OK[/green] Report saved to {output}')
    
    except Exception as e:
        console.print(f'[red]Error:[/red] {str(e)}')
        raise click.Abort()


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--profile', type=click.Choice(['safe', 'minimal', 'complete']), default='safe',
              help='Cleaning profile: safe, minimal, complete')
@click.option('--dry-run', is_flag=True, help='Preview changes without applying')
@click.option('--no-backup', is_flag=True, help='Skip backup creation')
@click.option('--recursive', '-r', is_flag=True, help='Process directory recursively')
def clean(path, profile, dry_run, no_backup, recursive):
    """Clean/remove metadata from file or directory."""
    path = Path(path)
    
    if path.is_dir():
        if not recursive:
            console.print('[yellow]Directory specified. Use -r to process all files.[/yellow]')
            return
        _clean_directory(path, profile, dry_run, not no_backup)
    else:
        _clean_single_file(path, profile, dry_run, not no_backup)


@cli.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--device', type=click.Choice(['smartphone', 'dslr', 'scanner']), 
              default='smartphone', help='Device profile for dummy data')
@click.option('--region', type=click.Choice(['US', 'EU', 'Asia']), default='US',
              help='Region for GPS coordinates')
@click.option('--gps/--no-gps', default=False, help='Include fake GPS coordinates')
@click.option('--dry-run', is_flag=True, help='Preview without applying')
def inject(file_path, device, region, gps, dry_run):
    """Inject dummy metadata into file (replacing existing)."""
    file_path = Path(file_path)
    
    try:
        console.print(f'[cyan]Injecting dummy metadata:[/cyan] {file_path.name}')
        console.print(f'Device profile: {device}')
        console.print(f'Region: {region}')
        console.print(f'Include GPS: {gps}')
        
        generator = DummyMetadataGenerator()
        
        if file_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.tiff', '.tif']:
            dummy_data = generator.generate_image_metadata(
                profile=device,
                include_gps=gps,
                region=region if gps else None,
            )
        else:
            dummy_data = generator.generate_document_metadata()
        
        console.print('[bold]Dummy metadata to inject:[/bold]')
        table = Table()
        table.add_column('Field', style='cyan')
        table.add_column('Value', style='white')
        
        for key, value in dummy_data.items():
            table.add_row(key, str(value))
        
        console.print(table)
        
        if dry_run:
            console.print('[yellow]DRY RUN - No changes applied[/yellow]')
            return
        
        engine = MetadataEngine()
        clean_result = engine.clean(file_path, profile='complete', create_backup=True)
        
        if not clean_result.success:
            console.print('[red]Failed to clean file first[/red]')
            for err in clean_result.errors:
                console.print(f'  {err}')
            return
        
        modify_result = engine.modify(
            file_path,
            fields_to_modify=dummy_data,
            create_backup=False,
        )
        
        if modify_result.success:
            console.print('[green]Dummy metadata injected successfully[/green]')
            console.print(f'  Backup saved: {clean_result.backup_path}')
        else:
            console.print('[red]Injection failed[/red]')
            for err in modify_result.errors:
                console.print(f'  {err}')
    
    except Exception as e:
        console.print(f'[red]Error:[/red] {str(e)}')
        raise click.Abort()


@cli.command()
@click.argument('file1', type=click.Path(exists=True))
@click.argument('file2', type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(), help='Save diff to file')
def diff(file1, file2, output):
    """Compare metadata between two files."""
    file1 = Path(file1)
    file2 = Path(file2)
    
    try:
        console.print('[cyan]Comparing metadata:[/cyan]')
        console.print(f'  File 1: {file1.name}')
        console.print(f'  File 2: {file2.name}')
        
        engine = MetadataEngine()
        analyzer = PrivacyAnalyzer()
        
        record1 = engine.extract(file1)
        record2 = engine.extract(file2)
        
        risk1 = analyzer.analyze(record1)
        risk2 = analyzer.analyze(record2)
        
        metadata_diff = analyzer.compare(record1, record2)
        
        console.print('[bold]Summary:[/bold]')
        console.print(f'  {file1.name}: {risk1.score}/100 risk score')
        console.print(f'  {file2.name}: {risk2.score}/100 risk score')
        console.print(f'  Risk Reduction: {metadata_diff.risk_reduction} points')
        
        _display_diff(metadata_diff)
        
        if output:
            report = analyzer.generate_diff_report(metadata_diff)
            Path(output).write_text(report)
            console.print(f'[green]OK[/green] Diff saved to {output}')
    
    except Exception as e:
        console.print(f'[red]Error:[/red] {str(e)}')
        raise click.Abort()


def _clean_single_file(file_path, profile, dry_run, create_backup):
    try:
        engine = MetadataEngine()
        analyzer = PrivacyAnalyzer()
        
        before = engine.extract(file_path)
        risk_before = analyzer.analyze(before)
        
        console.print(f'[cyan]Cleaning:[/cyan] {file_path.name}')
        console.print(f'  Profile: {profile}')
        console.print(f'  Risk (before): {risk_before.score}/100 [{risk_before.level.upper()}]')
        
        if dry_run:
            console.print('[yellow]DRY RUN - Changes that would be made:[/yellow]')
            sensitive_fields = before.get_sensitive_fields()
            for field in sensitive_fields[:10]:
                console.print(f'  Would remove: {field.key}')
            if len(sensitive_fields) > 10:
                console.print(f'  ... and {len(sensitive_fields) - 10} more')
            return
        
        result = engine.clean(file_path, profile=profile, dry_run=False, create_backup=create_backup)
        
        if result.success:
            after = engine.extract(file_path)
            risk_after = analyzer.analyze(after)
            
            console.print('[green]Cleaned successfully[/green]')
            console.print(f'  Risk (after): {risk_after.score}/100 [{risk_after.level.upper()}]')
            console.print(f'  Risk Reduction: {risk_before.score - risk_after.score} points')
            
            if result.backup_created:
                console.print(f'  Backup: {result.backup_path}')
        else:
            console.print('[red]Cleaning failed[/red]')
            for error in result.errors:
                console.print(f'  {error}')
    
    except Exception as e:
        console.print(f'[red]Error:[/red] {str(e)}')


def _clean_directory(directory, profile, dry_run, create_backup):
    console.print(f'[cyan]Processing directory:[/cyan] {directory}')
    console.print(f'  Profile: {profile}')
    
    if dry_run:
        console.print('  [yellow]DRY RUN mode[/yellow]')
    
    processor = BatchProcessor()
    results = processor.process_directory(
        directory,
        operation='clean',
        profile=profile,
        dry_run=dry_run,
        create_backup=create_backup,
    )
    
    success_count = sum(1 for r in results if r.success)
    fail_count = len(results) - success_count
    
    console.print('[bold]Results:[/bold]')
    console.print(f'  Total files: {len(results)}')
    console.print(f'  [green]Success: {success_count}[/green]')
    if fail_count > 0:
        console.print(f'  [red]Failed: {fail_count}[/red]')
        for r in results:
            if not r.success:
                console.print(f'    X {Path(r.file_path).name}: {r.errors}')


def _display_scan_results(record, risk):
    risk_color = {
        'critical': 'red',
        'high': 'orange1',
        'medium': 'yellow',
        'low': 'green',
        'none': 'green',
    }.get(risk.level, 'white')
    
    loc_str = '[red]Yes[/red]' if risk.location_exposed else '[green]No[/green]'
    id_str = '[red]Yes[/red]' if risk.identity_exposed else '[green]No[/green]'
    dev_str = '[red]Yes[/red]' if risk.device_fingerprint else '[green]No[/green]'
    pii_str = '[red]Yes[/red]' if risk.pii_detected else '[green]No[/green]'
    
    panel_content = f'[bold {risk_color}]{risk.score}/100 - {risk.level.upper()}[/bold {risk_color}]\n\n'
    panel_content += f'Location Exposed: {loc_str}\n'
    panel_content += f'Identity Exposed: {id_str}\n'
    panel_content += f'Device Fingerprint: {dev_str}\n'
    panel_content += f'PII Detected: {pii_str}'
    
    risk_panel = Panel(
        panel_content,
        title='Privacy Risk Assessment',
        border_style=risk_color,
    )
    console.print(risk_panel)
    
    if record.fields:
        table = Table(title=f'Metadata Fields ({len(record.fields)} total)')
        table.add_column('Field', style='cyan', width=25)
        table.add_column('Value', style='white', width=35)
        table.add_column('Risk', style='white', width=10)
        
        sorted_fields = sorted(record.fields, key=lambda f: f.risk_score, reverse=True)
        
        for field in sorted_fields[:20]:
            risk_badge = {
                'critical': '[red]O[/red] CRIT',
                'high': '[orange1]O[/orange1] HIGH',
                'medium': '[yellow]O[/yellow] MED',
                'low': '[green]O[/green] LOW',
                'none': '[dim]o[/dim] NONE',
            }.get(field.risk_level, '')
            
            value_str = str(field.value)
            if len(value_str) > 35:
                value_str = value_str[:32] + '...'
            
            table.add_row(field.key, value_str, risk_badge)
        
        if len(record.fields) > 20:
            table.add_row('[dim]...[/dim]', f'[dim]({len(record.fields) - 20} more)[/dim]', '')
        
        console.print(table)
    
    if risk.recommendations:
        console.print('[bold]Recommendations:[/bold]')
        for rec in risk.recommendations:
            console.print(f'  {rec}')


def _display_diff(diff):
    if diff.removed_fields:
        console.print(f'[red]Removed ({len(diff.removed_fields)}):[/red]')
        for field in diff.removed_fields[:15]:
            console.print(f'  - {field.key}: {field.value}')
        if len(diff.removed_fields) > 15:
            console.print(f'  ... and {len(diff.removed_fields) - 15} more')
    
    if diff.modified_fields:
        console.print(f'[yellow]Modified ({len(diff.modified_fields)}):[/yellow]')
        for old, new in diff.modified_fields[:10]:
            console.print(f'  ~ {old.key}: {old.value} -> {new.value}')
        if len(diff.modified_fields) > 10:
            console.print(f'  ... and {len(diff.modified_fields) - 10} more')
    
    if diff.added_fields:
        console.print(f'[green]Added ({len(diff.added_fields)}):[/green]')
        for field in diff.added_fields[:10]:
            console.print(f'  + {field.key}: {field.value}')
        if len(diff.added_fields) > 10:
            console.print(f'  ... and {len(diff.added_fields) - 10} more')
    
    if not diff.removed_fields and not diff.modified_fields and not diff.added_fields:
        console.print('[dim]No differences found.[/dim]')


if __name__ == '__main__':
    cli()
