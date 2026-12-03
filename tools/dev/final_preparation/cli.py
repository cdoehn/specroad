"""Explicit one-shot preparation commands; external scheduling remains external."""
import argparse
import json
from pathlib import Path
import sqlite3

from .files import destination, encoded, write


def parser():
    result = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = result.add_subparsers(dest='command', required=True)
    prepare = commands.add_parser('measure-prepare')
    from .fixtures import PRESETS
    prepare.add_argument('--fixture', choices=sorted(PRESETS), required=True)
    prepare.add_argument('--output', type=Path, required=True)
    run = commands.add_parser('measure-run')
    run.add_argument('--workspace', type=Path, required=True)
    run.add_argument('--expected-preparation-sha256', required=True)
    run.add_argument('--python', type=Path, required=True)
    run.add_argument('--distribution', choices=['module','pyz'], required=True)
    run.add_argument('--profile', choices=['standard','constrained'], required=True)
    run.add_argument('--output', type=Path, required=True)
    low = commands.add_parser('low-resource-prepare')
    low.add_argument('--output', type=Path, required=True)
    low = commands.add_parser('low-resource-run')
    low.add_argument('--directory', type=Path, required=True)
    low.add_argument('--expected-plan-sha256', required=True)
    low.add_argument('--python', type=Path, required=True)
    low.add_argument('--distribution', choices=['module','pyz'], required=True)
    low.add_argument('--output', type=Path, required=True)
    verify = commands.add_parser('low-resource-verify')
    verify.add_argument('--directory', type=Path, required=True)
    verify.add_argument('--results', type=Path, required=True)
    verify.add_argument('--expected-results-sha256', required=True)
    perf = commands.add_parser('performance-prepare')
    perf.add_argument('--fixture', choices=sorted(PRESETS), required=True)
    perf.add_argument('--output', type=Path, required=True)
    run = commands.add_parser('performance-run')
    run.add_argument('--directory', type=Path, required=True)
    run.add_argument('--expected-plan-sha256', required=True)
    run.add_argument('--python', type=Path, required=True)
    run.add_argument('--distribution', choices=['module','pyz'], required=True)
    run.add_argument('--output', type=Path, required=True)
    verify = commands.add_parser('performance-verify')
    verify.add_argument('--directory', type=Path, required=True)
    verify.add_argument('--results', type=Path, required=True)
    verify.add_argument('--expected-results-sha256', required=True)
    for name in ('profile-plan','profile-compare'):
        command = commands.add_parser(name)
        command.add_argument('--before-database', type=Path, required=True)
        command.add_argument('--before-run', required=True)
        command.add_argument('--output', type=Path, required=True)
        if name == 'profile-compare':
            command.add_argument('--after-database', type=Path, required=True)
            command.add_argument('--after-run', required=True)
    review = commands.add_parser('review-prepare')
    review.add_argument('--output', type=Path, required=True)
    check = commands.add_parser('review-verify')
    check.add_argument('--directory', type=Path, required=True)
    check.add_argument('--expected-sha256', required=True)
    return result


def main(root, argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command == 'low-resource-prepare':
            from .low_resource import prepare_low_resource
            value = prepare_low_resource(root,args.output)
        elif args.command == 'low-resource-run':
            from .low_resource import run_low_resource
            value = run_low_resource(args.directory,args.output,expected_plan_sha256=args.expected_plan_sha256,
                python=args.python,distribution=args.distribution)
        elif args.command == 'low-resource-verify':
            from .low_resource import verify_low_resource
            value = verify_low_resource(args.directory,args.results,expected_results_sha256=args.expected_results_sha256)
        elif args.command == 'performance-prepare':
            from .performance import prepare_performance
            value = prepare_performance(root,args.output,args.fixture)
        elif args.command == 'performance-run':
            from .performance import run_performance
            value = run_performance(args.directory,args.output,expected_plan_sha256=args.expected_plan_sha256,
                python=args.python,distribution=args.distribution)
        elif args.command == 'performance-verify':
            from .performance import verify_performance
            value = verify_performance(args.directory,args.results,expected_results_sha256=args.expected_results_sha256)
        elif args.command == 'measure-prepare':
            from .measurement import prepare
            value = prepare(root, args.output, args.fixture)
        elif args.command == 'measure-run':
            from .measurement import measure
            value = measure(args.workspace, args.output, expected_preparation_sha256=args.expected_preparation_sha256, python=args.python,
                distribution=args.distribution, profile=args.profile)
        elif args.command == 'review-prepare':
            from .review_package import prepare_reviews
            value = prepare_reviews(root,args.output)
        elif args.command == 'review-verify':
            from .review_package import verify_reviews
            value = verify_reviews(args.directory,args.expected_sha256,current_root=root)
        else:
            from .profiles import snapshot, comparison_plan, compare
            before = snapshot(args.before_database, args.before_run)
            if args.command == 'profile-plan':
                value = comparison_plan(before)
            else:
                value = compare(before, snapshot(args.after_database, args.after_run))
            with destination(args.output) as stage:
                write(stage, 'report.json', encoded(value))
                if args.command == 'profile-plan':
                    write(stage, 'selection.json', encoded(value['selection']))
        print(json.dumps(value, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        print(json.dumps(dict(error=type(error).__name__, reason=str(error), release_accepted=False)), file=__import__('sys').stderr)
        return 2
