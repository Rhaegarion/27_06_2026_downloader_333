/* ==========================================================================
   02_create_tables.sql  -  the 33 tables of Collation_Standard
   --------------------------------------------------------------------------
   Made from Collation_Standard_Schema_Overall.sql (SSMS script of
   12/03/2026). Every column, type, size, NULL / NOT NULL, IDENTITY,
   NOT FOR REPLICATION and primary key is exactly as in that script.
   The only additions: each CREATE TABLE is skipped if the table already
   exists, so the script can be run again safely.

   Run 01_create_database.sql first. Then open this file in SSMS and press
   Execute (F5). The database drop-down does not matter: the script starts
   with USE [Collation_Standard].
   ========================================================================== */
USE [Collation_Standard]
GO
/****** Object:  Table [dbo].[TpmDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[TpmDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[TpmDetails](
	[TpmNo] [varchar](250) NULL,
	[MsgId] [decimal](18, 0) NULL
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.TpmDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[ToDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[ToDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[ToDetails](
	[ToId] [int] IDENTITY(1,1) NOT NULL,
	[ToName] [varchar](250) NOT NULL,
 CONSTRAINT [PK_ToDetails] PRIMARY KEY CLUSTERED 
(
	[ToId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.ToDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[TempAudio]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[TempAudio]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[TempAudio](
	[AudioFile] [varchar](250) NULL
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.TempAudio already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[TcNo]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[TcNo]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[TcNo](
	[Name] [varchar](250) NOT NULL
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.TcNo already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[TargetProfile]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[TargetProfile]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[TargetProfile](
	[TargetId] [decimal](18, 0) IDENTITY(1,1) NOT NULL,
	[Name] [varchar](100) NULL,
	[Nationality] [varchar](100) NULL,
	[PhoneNo] [varchar](100) NULL,
	[Location] [varchar](100) NULL,
	[ActivitiesId] [int] NULL,
	[NatureofTransaction] [varchar](100) NULL,
	[Passport] [varchar](100) NULL,
	[Bankdetails] [varchar](255) NULL,
	[otherinfo] [varchar](1000) NULL,
	[GroupId] [int] NULL,
	[HandsetNo] [varchar](100) NULL,
 CONSTRAINT [PK_TargetProfile] PRIMARY KEY CLUSTERED 
(
	[TargetId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.TargetProfile already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Summits]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Summits]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Summits](
	[SummitId] [decimal](18, 0) IDENTITY(1,1) NOT NULL,
	[Name] [varchar](1000) NOT NULL,
	[Type] [varchar](100) NULL,
	[Date] [datetime] NOT NULL,
	[Venue] [varchar](100) NULL,
	[Participants] [varchar](1000) NULL,
	[Observers] [varchar](1000) NULL,
	[Reference] [varchar](1000) NULL,
 CONSTRAINT [PK_Summits] PRIMARY KEY CLUSTERED 
(
	[SummitId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Summits already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[SubCategoryDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[SubCategoryDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[SubCategoryDetails](
	[SubCategoryId] [int] IDENTITY(1,1) NOT NULL,
	[CategoryName] [varchar](500) NOT NULL,
	[SubCategoryName] [varchar](500) NOT NULL,
 CONSTRAINT [PK_SubCategoryDetails] PRIMARY KEY CLUSTERED 
(
	[SubCategoryId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.SubCategoryDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Status]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Status]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Status](
	[LoginId] [int] NOT NULL,
	[LoginName] [varchar](100) NOT NULL,
	[Status] [varchar](50) NOT NULL
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Status already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[StationMaster]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[StationMaster]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[StationMaster](
	[StationId] [int] IDENTITY(1,1) NOT NULL,
	[StationName] [varchar](50) NOT NULL,
	[StationCode] [varchar](50) NOT NULL,
 CONSTRAINT [PK_StationMaster] PRIMARY KEY CLUSTERED 
(
	[StationId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.StationMaster already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[StationDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[StationDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[StationDetails](
	[StationId] [int] IDENTITY(1,1) NOT NULL,
	[StationName] [varchar](100) NOT NULL,
 CONSTRAINT [PK_StationDetails] PRIMARY KEY CLUSTERED 
(
	[StationId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.StationDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Signatory]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Signatory]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Signatory](
	[Name] [varchar](250) NOT NULL,
	[StationId] [int] NULL
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Signatory already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Personality]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Personality]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Personality](
	[PersonalityId] [decimal](18, 0) IDENTITY(1,1) NOT NULL,
	[Name] [varchar](500) NOT NULL,
	[Country] [varchar](100) NOT NULL,
	[Designation] [varchar](1000) NULL,
	[ActivitiesId] [int] NULL,
	[PhoneNo] [varchar](1000) NULL,
	[Passport] [varchar](500) NULL,
	[BankDetails] [varchar](1000) NULL,
	[otherinfo] [varchar](5000) NULL,
	[Reference] [varchar](1000) NULL,
 CONSTRAINT [PK_Personality] PRIMARY KEY CLUSTERED 
(
	[PersonalityId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Personality already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Month]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Month]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Month](
	[MonthId] [int] IDENTITY(1,1) NOT NULL,
	[MonthName] [varchar](50) NOT NULL,
 CONSTRAINT [PK_Month] PRIMARY KEY CLUSTERED 
(
	[MonthId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Month already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[MessageDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[MessageDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[MessageDetails](
	[MessageId] [decimal](18, 0) IDENTITY(1,1) NOT FOR REPLICATION NOT NULL,
	[MessageNo] [varchar](10) NULL,
	[MessageDate] [datetime] NOT NULL,
	[Classification] [nvarchar](100) NULL,
	[EndTime] [nvarchar](4000) NULL,
	[CallReferenceNo] [nvarchar](4000) NULL,
	[LinkId] [int] NULL,
	[LanguageofCall] [nvarchar](100) NULL,
	[MessageType] [nvarchar](50) NULL,
	[StartTime] [nvarchar](4000) NULL,
	[Duration] [nvarchar](4000) NULL,
	[Subject] [nvarchar](max) NULL,
	[CallingNo] [varchar](4000) NULL,
	[CalledNo] [varchar](4000) NULL,
	[TranscribedBy] [int] NOT NULL,
	[LoggedBy] [int] NULL,
	[CategoryId] [int] NULL,
	[CallingParty] [nvarchar](4000) NULL,
	[CalledParty] [nvarchar](4000) NULL,
	[MsgText] [text] NULL,
	[Note] [nvarchar](4000) NULL,
	[FileName] [varchar](4000) NULL,
	[FaxPages] [varchar](50) NULL,
	[Addressee] [varchar](500) NULL,
	[LanguageId] [int] NULL,
	[Utility] [varchar](50) NULL,
	[Checked] [varchar](50) NULL,
	[Priority] [varchar](100) NULL,
	[Thi] [varchar](50) NULL,
	[Mode] [varchar](50) NULL,
	[CalledGroupId] [int] NULL,
	[CallingGroupId] [int] NULL,
	[Info] [varchar](500) NULL,
	[Summary] [text] NULL,
	[Comments] [text] NULL,
	[CdNo] [varchar](250) NULL,
	[FileNo] [varchar](250) NULL,
	[TcNo] [varchar](250) NULL,
	[Tli] [varchar](50) NULL,
	[cmbadd] [varchar](100) NULL,
	[cmbinfo] [varchar](100) NULL,
	[Collated] [varchar](50) NULL,
	[DespatchDate] [datetime] NULL,
	[OK] [varchar](50) NULL,
	[DB_insertionTime] [datetime] NULL,
	[Subcentric] [varchar](500) NULL,
	[InfoSubcentric] [varchar](500) NULL,
	[Branch] [varchar](100) NULL,
	[StationId] [int] NULL,
	[Region] [varchar](100) NULL,
	[Country] [varchar](100) NULL,
	[Domain] [varchar](100) NULL,
	[SubCategory] [varchar](500) NULL,
	[GpsLocation] [varchar](500) NULL,
	[UserGroup] [varchar](500) NULL,
 CONSTRAINT [PK_MessageDetails] PRIMARY KEY CLUSTERED 
(
	[MessageId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY] TEXTIMAGE_ON [PRIMARY]
END
ELSE
    PRINT 'dbo.MessageDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Login]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Login]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Login](
	[EmpId] [int] IDENTITY(1,1) NOT NULL,
	[EmpName] [varchar](100) NOT NULL,
	[IdNo] [varchar](50) NULL,
	[Unit] [varchar](100) NOT NULL,
	[Rank] [varchar](100) NULL,
	[UserName] [varchar](100) NULL,
	[Password] [varchar](50) NOT NULL,
	[Shortform] [varchar](50) NULL,
 CONSTRAINT [PK_Login] PRIMARY KEY CLUSTERED 
(
	[EmpId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Login already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[LinkDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[LinkDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[LinkDetails](
	[LinkId] [int] IDENTITY(1,1) NOT FOR REPLICATION NOT NULL,
	[LinkName] [varchar](100) NOT NULL,
	[FileNo] [varchar](250) NULL,
 CONSTRAINT [PK_LinkDetails] PRIMARY KEY CLUSTERED 
(
	[LinkId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.LinkDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[LanguageDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[LanguageDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[LanguageDetails](
	[LanguageId] [int] IDENTITY(1,1) NOT NULL,
	[LanguageName] [varchar](100) NOT NULL,
 CONSTRAINT [PK_LanguageDetails] PRIMARY KEY CLUSTERED 
(
	[LanguageId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.LanguageDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[IPADDRESS]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[IPADDRESS]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[IPADDRESS](
	[Column 0] [numeric](10, 0) NULL,
	[Column 1] [numeric](10, 0) NULL,
	[Column 2] [varchar](50) NULL,
	[Column 3] [varchar](50) NULL,
	[Column 4] [varchar](50) NULL,
	[Column 5] [varchar](50) NULL,
	[Column 6] [varchar](50) NULL,
	[Column 7] [varchar](50) NULL
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.IPADDRESS already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Institutions]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Institutions]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Institutions](
	[InstitutionId] [decimal](18, 0) IDENTITY(1,1) NOT NULL,
	[Name] [varchar](500) NOT NULL,
	[Country] [varchar](100) NOT NULL,
	[Details] [varchar](5000) NULL,
	[Profile] [varchar](5000) NULL,
	[Reference] [varchar](1000) NULL,
 CONSTRAINT [PK_Institutions] PRIMARY KEY CLUSTERED 
(
	[InstitutionId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Institutions already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[GroupDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[GroupDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[GroupDetails](
	[GroupID] [decimal](18, 0) IDENTITY(1,1) NOT NULL,
	[GroupName] [varchar](100) NOT NULL,
 CONSTRAINT [PK_GroupDetails] PRIMARY KEY CLUSTERED 
(
	[GroupID] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.GroupDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[FreeRecords]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[FreeRecords]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[FreeRecords](
	[Password] [varchar](100) NULL
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.FreeRecords already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Firms]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Firms]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Firms](
	[FirmsId] [decimal](18, 0) IDENTITY(1,1) NOT NULL,
	[Name] [varchar](500) NOT NULL,
	[Country] [varchar](100) NOT NULL,
	[Details] [varchar](5000) NULL,
	[Projects] [varchar](5000) NULL,
	[Reference] [varchar](1000) NULL,
 CONSTRAINT [PK_Firms] PRIMARY KEY CLUSTERED 
(
	[FirmsId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Firms already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[FaxDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[FaxDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[FaxDetails](
	[SampleId] [decimal](18, 0) IDENTITY(1,1) NOT NULL,
	[Type] [varchar](50) NULL,
	[SampleData] [image] NOT NULL,
	[Comments] [varchar](100) NOT NULL,
 CONSTRAINT [PK_FaxDetails] PRIMARY KEY CLUSTERED 
(
	[SampleId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY] TEXTIMAGE_ON [PRIMARY]
END
ELSE
    PRINT 'dbo.FaxDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[ExportPath]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[ExportPath]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[ExportPath](
	[Export_Id] [int] IDENTITY(1,1) NOT NULL,
	[Case_Name] [varchar](100) NOT NULL,
	[Path] [varchar](1000) NOT NULL,
 CONSTRAINT [PK_ExportPath] PRIMARY KEY CLUSTERED 
(
	[Export_Id] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.ExportPath already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Exercises]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Exercises]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Exercises](
	[ExerciseId] [decimal](18, 0) IDENTITY(1,1) NOT NULL,
	[Year] [varchar](50) NOT NULL,
	[Month] [varchar](50) NOT NULL,
	[Name] [varchar](1000) NOT NULL,
	[Description] [varchar](8000) NULL,
 CONSTRAINT [PK_Exercises] PRIMARY KEY CLUSTERED 
(
	[ExerciseId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Exercises already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[DomainDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[DomainDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[DomainDetails](
	[DomainId] [int] IDENTITY(1,1) NOT NULL,
	[DomainName] [varchar](100) NOT NULL,
 CONSTRAINT [PK_DomainDetails] PRIMARY KEY CLUSTERED 
(
	[DomainId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.DomainDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[CountryDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[CountryDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[CountryDetails](
	[CountryId] [decimal](18, 0) IDENTITY(1,1) NOT NULL,
	[CountryName] [varchar](100) NOT NULL,
 CONSTRAINT [PK_CountryDetails] PRIMARY KEY CLUSTERED 
(
	[CountryId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.CountryDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Continents]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Continents]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Continents](
	[ContinentId] [int] IDENTITY(1,1) NOT NULL,
	[Continent] [varchar](100) NOT NULL,
	[Country] [varchar](100) NOT NULL,
 CONSTRAINT [PK_Continents] PRIMARY KEY CLUSTERED 
(
	[ContinentId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Continents already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[CategoryDetailsNew]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[CategoryDetailsNew]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[CategoryDetailsNew](
	[CategoryId] [int] IDENTITY(1,1) NOT NULL,
	[Domain] [varchar](100) NOT NULL,
	[CategoryName] [varchar](500) NOT NULL,
	[Addressee] [varchar](500) NULL,
	[Info] [varchar](500) NULL,
 CONSTRAINT [PK_CategoryDetailsNew] PRIMARY KEY CLUSTERED 
(
	[CategoryId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.CategoryDetailsNew already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[CategoryDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[CategoryDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[CategoryDetails](
	[CategoryId] [int] IDENTITY(1,1) NOT FOR REPLICATION NOT NULL,
	[CategoryName] [varchar](100) NOT NULL,
	[Addressee] [varchar](250) NULL,
 CONSTRAINT [PK_CategoryDetails] PRIMARY KEY CLUSTERED 
(
	[CategoryId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.CategoryDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[BranchDetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[BranchDetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[BranchDetails](
	[BranchId] [int] IDENTITY(1,1) NOT NULL,
	[BranchName] [varchar](100) NOT NULL,
 CONSTRAINT [PK_BranchDetails] PRIMARY KEY CLUSTERED 
(
	[BranchId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.BranchDetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Activitydetails]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Activitydetails]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Activitydetails](
	[ActivitiesId] [decimal](18, 0) IDENTITY(1,1) NOT NULL,
	[ActivityName] [varchar](100) NOT NULL,
 CONSTRAINT [PK_Activitydetails] PRIMARY KEY CLUSTERED 
(
	[ActivitiesId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Activitydetails already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
/****** Object:  Table [dbo].[Abbreviations]    Script Date: 12/03/2026 16:10:30 ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
SET ANSI_PADDING ON
GO
IF OBJECT_ID(N'[dbo].[Abbreviations]', N'U') IS NULL
BEGIN
CREATE TABLE [dbo].[Abbreviations](
	[AbbreviationId] [decimal](18, 0) IDENTITY(1,1) NOT NULL,
	[ShortForm] [varchar](100) NOT NULL,
	[LongForm] [varchar](1000) NOT NULL,
 CONSTRAINT [PK_Abbreviations] PRIMARY KEY CLUSTERED 
(
	[AbbreviationId] ASC
)WITH (PAD_INDEX  = OFF, STATISTICS_NORECOMPUTE  = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS  = ON, ALLOW_PAGE_LOCKS  = ON) ON [PRIMARY]
) ON [PRIMARY]
END
ELSE
    PRINT 'dbo.Abbreviations already exists - left unchanged';
GO
SET ANSI_PADDING OFF
GO
