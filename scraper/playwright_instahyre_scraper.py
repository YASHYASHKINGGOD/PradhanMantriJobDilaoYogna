#!/usr/bin/env python3

import csv
import re
import time
import json
import asyncio
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from playwright.async_api import async_playwright, Page, Browser, BrowserContext
from playwright.sync_api import sync_playwright

class PlaywrightInstahyreScraperAsync:
    def __init__(self, headless=True, max_workers=3):
        """Initialize Playwright-based scraper with better resource management"""
        self.headless = headless
        self.max_workers = max_workers
        self.browser = None
        self.context = None
        self.current_page = 1

    async def start_browser(self):
        """Start Playwright browser with optimized settings"""
        self.playwright = await async_playwright().start()

        # Launch browser with optimized settings for scraping
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            args=[
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-gpu',
                '--disable-web-security',
                '--disable-features=VizDisplayCompositor',
                '--disable-background-timer-throttling',
                '--disable-renderer-backgrounding',
                '--disable-backgrounding-occluded-windows',
                '--disable-blink-features=AutomationControlled',
                '--memory-pressure-off',
                '--disable-extensions',
                '--disable-default-apps',
                '--disable-component-extensions-with-background-pages'
            ]
        )

        # Create new context for better isolation
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )

        print("✅ Playwright browser started successfully")

    async def close_browser(self):
        """Clean browser shutdown"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if hasattr(self, 'playwright'):
            await self.playwright.stop()
        print("🛑 Playwright browser closed")

    async def restart_browser(self):
        """Restart browser to free memory"""
        print("🔄 Restarting browser to free memory...")
        await self.close_browser()
        await asyncio.sleep(2)
        await self.start_browser()
        print("✅ Browser restarted successfully")

    def extract_job_id_from_url(self, url):
        """Extract job ID from Instahyre URL"""
        if not url:
            return None
        match = re.search(r'job-(\d+)-', url)
        return match.group(1) if match else None

    async def navigate_to_page(self, page: Page, target_page: int):
        """Navigate to target page efficiently using Playwright"""
        try:
            # Start from main page
            print(f"🔄 Navigating to page 1...")
            await page.goto("https://www.instahyre.com/product-management-jobs/", wait_until="networkidle")
            await asyncio.sleep(3)

            if target_page == 1:
                return True

            current_page = 1
            while current_page < target_page:
                next_page = current_page + 1
                print(f"🔄 Navigating from page {current_page} to {next_page}")

                try:
                    # Wait for pagination to be visible
                    await page.wait_for_selector(".pagination.ng-scope", timeout=10000)

                    # Try multiple selectors for next page
                    selectors_to_try = [
                        f"//div[@class='pagination ng-scope']//li[text()='{next_page}']",
                        f"//div[@class='pagination ng-scope']//li[contains(text(), '{next_page}')]",
                        "//div[@class='pagination ng-scope']//li[contains(text(), 'Next')]"
                    ]

                    clicked = False
                    for selector in selectors_to_try:
                        try:
                            element = page.locator(selector).first
                            if await element.is_visible():
                                # Get job IDs before click for verification
                                before_jobs = await page.locator('a[id="employer-profile-opportunity"]').all()
                                before_urls = [await job.get_attribute('href') for job in before_jobs[:2]]

                                # Click next page
                                await element.scroll_into_view_if_needed()
                                await asyncio.sleep(1)
                                await element.click()

                                # Wait for navigation and content change
                                await asyncio.sleep(5)
                                await page.wait_for_selector('a[id="employer-profile-opportunity"]', timeout=15000)

                                # Verify content changed
                                after_jobs = await page.locator('a[id="employer-profile-opportunity"]').all()
                                after_urls = [await job.get_attribute('href') for job in after_jobs[:2]]

                                if after_urls != before_urls and len(after_urls) > 0:
                                    current_page = next_page
                                    clicked = True
                                    print(f"✅ Successfully navigated to page {current_page}")
                                    break
                                else:
                                    print(f"⚠️ Content didn't change, trying next selector...")
                                    continue

                        except Exception as e:
                            print(f"⚠️ Selector {selector} failed: {str(e)}")
                            continue

                    if not clicked:
                        print(f"❌ Failed to navigate to page {next_page}")
                        return False

                except Exception as e:
                    print(f"❌ Error during navigation: {str(e)}")
                    return False

            print(f"✅ Successfully reached page {target_page}")
            return True

        except Exception as e:
            print(f"❌ Navigation error: {str(e)}")
            return False

    async def collect_job_links_from_page(self, page_num: int):
        """Collect job links from a specific page"""
        print(f"📄 Collecting job links from page {page_num}")

        try:
            page = await self.context.new_page()

            # Navigate to target page
            if not await self.navigate_to_page(page, page_num):
                await page.close()
                return []

            # Wait for job cards to load
            await page.wait_for_selector('a[id="employer-profile-opportunity"]', timeout=15000)

            # Get all job links
            job_elements = await page.locator('a[id="employer-profile-opportunity"]').all()
            job_links = []

            print(f"📋 Found {len(job_elements)} job cards on page {page_num}")

            for i, job_element in enumerate(job_elements):
                try:
                    job_url = await job_element.get_attribute('href')
                    if job_url:
                        job_links.append({
                            'url': job_url,
                            'job_id': self.extract_job_id_from_url(job_url),
                            'page': page_num,
                            'position': i + 1
                        })
                except Exception as e:
                    print(f"⚠️ Error collecting job URL {i+1}: {str(e)}")
                    continue

            print(f"✅ Page {page_num}: Collected {len(job_links)} job links")
            await page.close()
            return job_links

        except Exception as e:
            print(f"❌ Error collecting links from page {page_num}: {str(e)}")
            return []

    async def scrape_job_details_by_url(self, job_info: dict):
        """Scrape job details using a new page context"""
        job_data = {
            'job_id': job_info.get('job_id', ''),
            'company_name': '',
            'job_title': '',
            'location': '',
            'experience_required': '',
            'company_size': '',
            'job_url': job_info.get('url', ''),
            'about_company': '',
            'job_description': '',
            'requirements': '',
            'tech_stack': '',
            'function_category': '',
            'job_skills': '',
            'benefits': '',
            'why_work_here': '',
            'interview_process': '',
            'full_text': '',
            'page_number': job_info.get('page', ''),
            'page_position': job_info.get('position', '')
        }

        page = None
        try:
            page = await self.context.new_page()

            # Navigate to job page
            await page.goto(job_info['url'], wait_until="networkidle", timeout=30000)

            # Wait for main content to load
            await page.wait_for_selector(".content-block.employer-profile-sections.profile-detail-page", timeout=15000)

            # Extract full text
            main_content = page.locator(".content-block.employer-profile-sections.profile-detail-page")
            job_data['full_text'] = await main_content.text_content()

            # Extract specific sections
            await self.extract_sections_playwright(page, job_data)

            return job_data

        except Exception as e:
            print(f"❌ Error scraping job {job_info.get('job_id', 'unknown')}: {str(e)}")
            return job_data
        finally:
            if page:
                await page.close()

    async def extract_sections_playwright(self, page: Page, job_data: dict):
        """Extract job sections using Playwright selectors"""
        try:
            # Extract job title
            try:
                title_element = page.locator("h1.overflow-wrap-anywhere").first
                if await title_element.is_visible():
                    job_data['job_title'] = await title_element.text_content()
            except:
                pass

            # Extract company name
            try:
                company_element = page.locator("h2.company-name").first
                if await company_element.is_visible():
                    job_data['company_name'] = await company_element.text_content()
            except:
                pass

            # Extract location and experience
            try:
                job_locations = page.locator(".job-locations span").all()
                for span in await job_locations:
                    span_text = await span.text_content()
                    if "Years" in span_text:
                        experience = self.extract_experience_years(span_text)
                        if experience:
                            job_data['experience_required'] = experience
                    elif await span.locator(".fa-map-marker").count() > 0:
                        location_text = span_text.replace("", "").strip()
                        if location_text:
                            job_data['location'] = location_text
            except:
                pass

            # Extract company info
            try:
                about_section = page.locator("#employer-summary .profile-content .quill-formatted").first
                if await about_section.is_visible():
                    job_data['about_company'] = await about_section.text_content()

                    # Extract company size from about text
                    company_size = self.extract_company_size(job_data['about_company'])
                    if company_size:
                        job_data['company_size'] = company_size
            except:
                pass

            # Extract job description and function category
            try:
                # Function category
                function_info = page.locator("#job-description p").first
                if await function_info.is_visible():
                    function_text = await function_info.text_content()
                    if "Function:" in function_text:
                        job_data['function_category'] = function_text.replace("Function:", "").strip()

                # Job skills
                skills_section = page.locator("#job-description .skills-container ul.tags li")
                skills_elements = await skills_section.all()
                skills = []
                for skill_elem in skills_elements:
                    skill_text = await skill_elem.text_content()
                    if skill_text:
                        skills.append(skill_text.strip())
                job_data['job_skills'] = ', '.join(skills)

                # Job description
                job_desc_content = page.locator("#job-description .profile-content.job-description").first
                if await job_desc_content.is_visible():
                    full_job_text = await job_desc_content.text_content()
                    requirements_text = self.extract_requirements_robustly(full_job_text)
                    
                    # Debug logging
                    if requirements_text:
                        print(f"  📝 Found requirements: {len(requirements_text)} chars")
                    
                    job_data['requirements'] = requirements_text

                    if requirements_text and "Requirements:" in full_job_text:
                        job_desc_clean = full_job_text.split("Requirements:")[0].strip()
                        job_data['job_description'] = job_desc_clean
                    else:
                        job_data['job_description'] = full_job_text
            except:
                pass

            # Extract additional sections
            await self.extract_additional_sections_playwright(page, job_data)

        except Exception as e:
            print(f"Error extracting sections: {str(e)}")

    async def extract_additional_sections_playwright(self, page: Page, job_data: dict):
        """Extract additional sections like benefits, why work here, etc."""
        try:
            # Benefits
            benefits_section = page.locator("#benefits .profile-content.benefits-container p").first
            if await benefits_section.is_visible():
                job_data['benefits'] = (await benefits_section.text_content()).replace('•', ',')
        except:
            pass

        try:
            # Why work here
            why_us_section = page.locator("#why-us .profile-content .quill-formatted").first
            if await why_us_section.is_visible():
                why_us_text = await why_us_section.text_content()
                job_data['why_work_here'] = why_us_text

                if not job_data['company_size']:
                    company_size = self.extract_company_size(why_us_text)
                    if company_size:
                        job_data['company_size'] = company_size
        except:
            pass

        try:
            # Interview process
            interview_section = page.locator("#interview_process .profile-content .quill-formatted").first
            if await interview_section.is_visible():
                job_data['interview_process'] = await interview_section.text_content()
        except:
            pass

        try:
            # Tech stack
            tech_stack_items = page.locator("#tech_stack ul.tags li")
            tech_elements = await tech_stack_items.all()
            tech_list = []
            for tech_elem in tech_elements:
                tech_text = await tech_elem.text_content()
                if tech_text:
                    tech_list.append(tech_text.strip())

            if tech_list:
                if job_data['tech_stack']:
                    job_data['tech_stack'] += ', ' + ', '.join(tech_list)
                else:
                    job_data['tech_stack'] = ', '.join(tech_list)
        except:
            pass

    def extract_experience_years(self, text):
        """Extract years of experience from text"""
        if not text:
            return ""

        experience_patterns = [
            r'(\d+[-–]\d+)\s*years?',
            r'(\d+\+?)\s*years?',
            r'(\d+[-–]\d+)\s*yrs?',
            r'(\d+\+?)\s*yrs?'
        ]

        for pattern in experience_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1) + " Years"

        return ""

    def extract_company_size(self, text):
        """Extract company size from text"""
        if not text:
            return ""

        size_patterns = [
            r'(\d+[-–]\d+)\s*employees?',
            r'(\d+\+?)\s*employees?',
            r'(\d+[-–]\d+)\s*people',
            r'(\d+\+?)\s*people',
            r'team\s+of\s+(\d+[-–]\d+)',
            r'team\s+of\s+(\d+\+?)',
            r'(\d+\+?)\s*member\s+team',
            r'(\d+[-–]\d+)\s*members?',
            r'(\d+\+?)\s*members?',
            r'over\s+(\d+)\s+employees?',
            r'more\s+than\s+(\d+)\s+employees?'
        ]

        for pattern in size_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                size = match.group(1)
                if 'over' in pattern or 'more than' in pattern:
                    return f"{size}+ employees"
                else:
                    return size + " employees"

        if re.search(r'startup|small\s+team', text, re.IGNORECASE):
            return "Startup (Small team)"
        elif re.search(r'multinational|enterprise|corporation', text, re.IGNORECASE):
            return "Enterprise (Large company)"

        return ""

    def extract_requirements_robustly(self, full_text):
        """Extract requirements using multiple strategies"""
        # First try patterns with newlines
        req_patterns = [
            r'Requirements?[:\s]*\n(.*?)(?=\n\n|\n[A-Z][a-z]+:|$)',
            r'Qualifications?[:\s]*\n(.*?)(?=\n\n|\n[A-Z][a-z]+:|$)',
            r'Skills? Required[:\s]*\n(.*?)(?=\n\n|\n[A-Z][a-z]+:|$)',
            r'Must Have[:\s]*\n(.*?)(?=\n\n|\n[A-Z][a-z]+:|$)',
            r'What [Ww]e\'?re [Ll]ooking [Ff]or[:\s]*\n(.*?)(?=\n\n|\n[A-Z][a-z]+:|$)',
        ]

        for pattern in req_patterns:
            match = re.search(pattern, full_text, re.IGNORECASE | re.DOTALL)
            if match:
                requirements = match.group(1).strip()
                if len(requirements) > 20:
                    return requirements

        # Try patterns without newlines (for continuous text)
        req_patterns_no_newline = [
            r'Requirements?:\s*(.*?)(?=Responsibilities:|Preferred Skills?:|$)',
            r'Qualifications?:\s*(.*?)(?=Responsibilities:|Preferred Skills?:|$)',
            r'Skills? Required:\s*(.*?)(?=Responsibilities:|Preferred Skills?:|$)',
            r'Must Have:\s*(.*?)(?=Responsibilities:|Preferred Skills?:|$)',
            r'What [Ww]e\'?re [Ll]ooking [Ff]or:\s*(.*?)(?=Responsibilities:|Preferred Skills?:|$)',
        ]

        for pattern in req_patterns_no_newline:
            match = re.search(pattern, full_text, re.IGNORECASE | re.DOTALL)
            if match:
                requirements = match.group(1).strip()
                if len(requirements) > 20:
                    return requirements

        return ""

    def is_product_manager_role(self, job_data):
        """Check if a job is actually a Product Manager role with strict filtering"""
        job_title = job_data.get('job_title', '').lower()

        # STRICT exclusion patterns
        strict_exclusions = [
            r'backend\s+developer', r'frontend\s+developer', r'full\s+stack\s+developer',
            r'software\s+engineer', r'software\s+developer', r'react\s+developer',
            r'node\.?js\s+developer', r'python\s+developer', r'java\s+developer',
            r'devops\s+engineer', r'data\s+scientist', r'data\s+engineer',
            r'machine\s+learning\s+engineer', r'ml\s+engineer', r'ai\s+engineer',
            r'qa\s+engineer', r'test\s+engineer', r'quality\s+assurance',
            r'ui\/ux\s+designer', r'graphic\s+designer', r'sales\s+manager',
            r'marketing\s+manager', r'business\s+development', r'technical\s+writer',
            r'customer\s+support', r'operations', r'human\s+resources',
            r'recruiter', r'data\s+entry'
        ]

        # Check strict exclusions
        for pattern in strict_exclusions:
            if re.search(pattern, job_title):
                return False

        # STRICT Product Manager patterns
        pm_patterns = [
            r'^product\s+manager$', r'^senior\s+product\s+manager$',
            r'^sr\.?\s+product\s+manager$', r'^associate\s+product\s+manager$',
            r'^principal\s+product\s+manager$', r'^lead\s+product\s+manager$',
            r'^head\s+of\s+product$', r'^director\s+of?\s+product',
            r'^vp\s+product', r'^vice\s+president\s+product',
            r'^chief\s+product\s+officer', r'^group\s+product\s+manager$',
            r'^staff\s+product\s+manager$', r'^product\s+owner$',
            r'^technical\s+product\s+manager$', r'product\s+management',
            r'product\s+development', r'new\s+product\s+introduction',
            r'product\s+strategy', r'product\s+launch',
            r'digital\s+product\s+manager', r'founding\s+product\s+manager',
            r'^apm$', r'^spm$', r'^pm$', r'product\s+development\s+manager'
        ]

        # Check PM patterns
        for pattern in pm_patterns:
            if re.search(pattern, job_title.strip()):
                return True

        return False

    async def scrape_pages_efficiently_async(self, start_page=15, target_jobs=250, max_empty_pages=5):
        """Efficiently scrape pages using Playwright with better memory management"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        print(f"🚀 PLAYWRIGHT LARGE-SCALE SCRAPER")
        print(f"🎯 Target: {target_jobs} more PM jobs")
        print(f"📊 Starting from page {start_page}")
        print(f"🔧 Using Playwright for better stability")
        print("=" * 70)

        await self.start_browser()

        all_job_links = []
        current_page = start_page
        consecutive_empty_pages = 0
        processed_pages = []

        # Phase 1: Collect all job links
        print(f"\n📋 PHASE 1: COLLECTING JOB LINKS FROM PAGE {start_page}+")
        print("-" * 60)

        try:
            while consecutive_empty_pages < max_empty_pages:
                print(f"\n🔍 Processing page {current_page} (Total links: {len(all_job_links)})")

                # Restart browser every 10 pages to free memory
                if (current_page - start_page) % 10 == 0 and current_page > start_page:
                    print("🔄 Restarting browser for memory management...")
                    await self.restart_browser()

                page_links = await self.collect_job_links_from_page(current_page)

                if page_links and len(page_links) > 0:
                    all_job_links.extend(page_links)
                    processed_pages.append(current_page)
                    consecutive_empty_pages = 0
                    print(f"✅ Page {current_page}: {len(page_links)} links collected (Total: {len(all_job_links)})")
                else:
                    consecutive_empty_pages += 1
                    print(f"❌ Page {current_page}: No links found ({consecutive_empty_pages}/{max_empty_pages} empty)")

                    if consecutive_empty_pages >= max_empty_pages:
                        print(f"🛑 Stopping after {consecutive_empty_pages} consecutive empty pages")
                        break

                current_page += 1
                await asyncio.sleep(2)

                # Safety limit
                if current_page > start_page + 30:
                    print("🛑 Reached safety limit of 30 additional pages")
                    break

            if not all_job_links:
                print("❌ No job links collected")
                return None, None

            print(f"\n✅ PHASE 1 COMPLETE: {len(all_job_links)} total job links collected")

            # Phase 2: Process jobs in batches
            print(f"\n🔄 PHASE 2: PARALLEL JOB PROCESSING")
            print(f"👥 Processing {len(all_job_links)} jobs")
            print("-" * 50)

            all_jobs_data = []
            batch_size = 20  # Smaller batches for stability

            for batch_start in range(0, len(all_job_links), batch_size):
                batch_end = min(batch_start + batch_size, len(all_job_links))
                batch_links = all_job_links[batch_start:batch_end]

                print(f"\n🔄 Processing batch {batch_start//batch_size + 1}: Jobs {batch_start+1}-{batch_end}")

                # Process batch sequentially to avoid overwhelming the browser
                batch_pm_jobs = 0
                for i, job_info in enumerate(batch_links):
                    try:
                        job_data = await self.scrape_job_details_by_url(job_info)

                        if self.is_product_manager_role(job_data):
                            all_jobs_data.append(job_data)
                            batch_pm_jobs += 1
                            print(f"✅ [{batch_start + i + 1}/{len(all_job_links)}] Added PM: {job_data['job_title']}")

                            # Stop if we've reached target
                            if len(all_jobs_data) >= target_jobs:
                                print(f"🎯 TARGET REACHED: {len(all_jobs_data)} PM jobs!")
                                break
                        else:
                            print(f"❌ [{batch_start + i + 1}/{len(all_job_links)}] Skipped: {job_data['job_title']}")

                    except Exception as e:
                        print(f"❌ Error processing job: {str(e)}")

                print(f"📊 Batch {batch_start//batch_size + 1}: {batch_pm_jobs} PM jobs found")
                print(f"📊 Total PM jobs so far: {len(all_jobs_data)}")

                # Save intermediate results
                if (batch_start//batch_size + 1) % 3 == 0:
                    intermediate_file = f'playwright_pm_jobs_{batch_start//batch_size + 1}batches_{timestamp}.json'
                    self.save_to_json(all_jobs_data, intermediate_file)
                    print(f"💾 Intermediate save: {len(all_jobs_data)} jobs")

                # Check if target reached
                if len(all_jobs_data) >= target_jobs:
                    break

                await asyncio.sleep(1)

            # Final save
            if not all_jobs_data:
                print("❌ No Product Manager jobs found")
                return None, None

            unique_jobs = self.remove_duplicates(all_jobs_data)

            output_file = f'playwright_pm_jobs_{start_page}onwards_{timestamp}.csv'
            json_file = output_file.replace('.csv', '.json')

            self.save_to_csv(unique_jobs, output_file)
            self.save_to_json(unique_jobs, json_file)

            print(f"\n🎉 PLAYWRIGHT SCRAPING COMPLETED!")
            print(f"📊 Pages processed: {start_page} to {current_page-1}")
            print(f"📊 Total PM jobs found: {len(unique_jobs)}")
            print(f"📁 Data saved to: {json_file}")

            return json_file, len(unique_jobs)

        finally:
            await self.close_browser()

    def remove_duplicates(self, jobs_data):
        """Remove duplicate jobs based on job_id"""
        seen_ids = set()
        unique_jobs = []

        for job in jobs_data:
            job_id = job.get('job_id')
            if job_id and job_id not in seen_ids:
                seen_ids.add(job_id)
                unique_jobs.append(job)

        return unique_jobs

    def save_to_csv(self, jobs_data, filename):
        """Save jobs data to CSV file"""
        if not jobs_data:
            return

        fieldnames = jobs_data[0].keys()
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(jobs_data)

    def save_to_json(self, jobs_data, filename):
        """Save jobs data to JSON file"""
        with open(filename, 'w', encoding='utf-8') as jsonfile:
            json.dump(jobs_data, jsonfile, indent=2, ensure_ascii=False)

# Synchronous wrapper for easier usage
class PlaywrightInstahyreScraperSync:
    def __init__(self, headless=True, max_workers=3):
        self.async_scraper = PlaywrightInstahyreScraperAsync(headless, max_workers)

    def scrape_pages_efficiently(self, start_page=22, target_jobs=200, max_empty_pages=5):
        """Synchronous wrapper for async scraping"""
        return asyncio.run(
            self.async_scraper.scrape_pages_efficiently_async(
                start_page=start_page,
                target_jobs=target_jobs,
                max_empty_pages=max_empty_pages
            )
        )

async def main():
    """Main function to run Playwright scraper"""
    print("🚀 PLAYWRIGHT-BASED INSTAHYRE SCRAPER")
    print("📊 Replacing Selenium with Playwright for better stability")
    print("🎯 Target: Scrape remaining jobs to reach 480+ total")
    print("=" * 70)

    scraper = PlaywrightInstahyreScraperAsync(headless=True, max_workers=3)

    # Continue from page 22 (where Selenium scraper left off)
    json_file, jobs_count = await scraper.scrape_pages_efficiently_async(
        start_page=22,
        target_jobs=200,  # Target 200 more jobs
        max_empty_pages=5
    )

    if json_file:
        print(f"\n🎉 SUCCESS! Found {jobs_count} Product Manager jobs")
        print(f"📁 Data saved to: {json_file}")
        return json_file, jobs_count
    else:
        print("❌ Scraping failed")
        return None, 0

if __name__ == "__main__":
    asyncio.run(main())

