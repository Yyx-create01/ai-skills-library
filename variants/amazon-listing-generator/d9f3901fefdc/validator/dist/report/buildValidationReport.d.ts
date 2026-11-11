/**
 * buildValidationReport.ts — Report formatting utilities
 */
import { ValidationReport } from '../types';
/** Format a report as console-friendly text */
export declare function formatConsoleReport(report: ValidationReport): string;
/** Generate HTML report */
export declare function buildHtmlReport(report: ValidationReport): string;
